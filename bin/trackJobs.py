#!/usr/bin/env python3
#---------------------------------------------------------------------------------------------------
# trackJobs.py -- record every Kraken job attempt in the Bambu database and predict job durations.
#
#   trackJobs.py create                      create the tables JobAttempts and JobRates (once)
#   trackJobs.py update [--full]             read the schedd queue and history, update JobAttempts,
#                                            refresh JobRates once an hour (--full: whole history)
#   trackJobs.py rates                       recompute JobRates now
#   trackJobs.py predict <config> <version>  per dataset: remaining files/events, expected CPU time
#                                            and the time to finish at the current number of slots
#   trackJobs.py overdue [factor]            running jobs that take longer than factor (default 3)
#                                            times their expected run time
#   trackJobs.py sites   <config> <version>  seconds per event by site
#   trackJobs.py progress <config> <version> [dataset [file]]   running jobs: events processed
#                                            so far (reported by the job every 5 min via chirp,
#                                            else '~' estimated from the site rate) and time left
#   trackJobs.py plot    <config> <version> <dataset> [out.png]   job durations of a dataset:
#                                            histogram (succeeded/failed) and duration vs events
#   trackJobs.py show    <config> <version> [dataset [file]]  all attempts of a dataset or a file,
#                                            without dataset of all datasets of the campaign
#
# Source of the data: condor_q and condor_history on the schedd (SCHEDD_HOST, submit06). Both
# submitting accounts ($KRAKEN_SUBMITTERS, see python/submitters.py) end up there. A job is identified by its
# Arguments as written by python/task.py:
#
#   cmsRun <config> <version> <py> <dataset> <GPACK> <lfn> <tag>
#
# so a work unit is (RequestId, FileName=GPACK) where RequestId stands for config, version and
# dataset and FileName joins to Lfns (NEvents of the input) and to Files (the unit is done). An
# attempt is one condor job (Schedd, ClusterId, ProcId); the Owner is a property of the attempt,
# the same file can be tried by both accounts.
#
# Times are unix seconds. RunTime = EndDate - LastStartDate is the length of the last execution
# (the one that finished), WallTime is condor's RemoteWallClockTime (all executions).
#---------------------------------------------------------------------------------------------------
import os,sys,json,time,signal,subprocess,statistics
import MySQLdb
import submitters

SCHEDD = os.getenv('KRAKEN_TRACK_SCHEDD','') or \
         subprocess.run(['condor_config_val','SCHEDD_HOST'],capture_output=True,text=True).stdout.strip()
OWNERS = submitters.owners()     # all submitting accounts ($KRAKEN_SUBMITTERS)
CONSTRAINT = 'stringListMember(Owner,"%s") && regexp("/%s$",Cmd)' \
             %(','.join(OWNERS),os.getenv('KRAKEN_SCRIPT','releaseKraken.sh').replace('.','\\.'))
RATES_EVERY = 3600              # seconds between automatic JobRates updates
RATES_DAYS  = 30                # completed jobs of the last RATES_DAYS days go into the rates
MIN_JOBS    = 10                # below this a request uses the campaign wide rate

ATTRS = [ 'ClusterId','ProcId','Owner','Args','JobStatus','QDate','JobStartDate',
          'JobCurrentStartExecutingDate','CompletionDate','EnteredCurrentStatus',
          'RemoteWallClockTime','RemoteUserCpu','RemoteSysCpu','NumJobStarts','ExitCode',
          'HoldReasonCode','RemoteHost','LastRemoteHost','MATCH_EXP_JOB_GLIDEIN_Site',
          'RequestCpus','MemoryUsage','KrakenEventsDone','KrakenEventsTime' ]

STATUS = { 1:'idle', 2:'running', 3:'removed', 4:'completed', 5:'held', 6:'transfer', 7:'suspended' }
FINAL = (3,4)

TABLES = [ """
CREATE TABLE IF NOT EXISTS JobAttempts (
  Schedd        varchar(64)  NOT NULL,
  ClusterId     int unsigned NOT NULL,
  ProcId        int unsigned NOT NULL,
  Owner         varchar(32)  NOT NULL,
  RequestId     mediumint    NOT NULL           COMMENT 'Requests: config, version, dataset',
  RequestPy     varchar(33)  NOT NULL,
  FileName      varchar(255) NOT NULL           COMMENT 'GPACK, joins Lfns and Files',
  Tag           varchar(64)  NOT NULL           COMMENT 'tmp_ tag of the submission',
  NEvents       mediumint    NOT NULL DEFAULT -1 COMMENT 'input events (Lfns)',
  Status        tinyint      NOT NULL           COMMENT 'condor JobStatus 1 idle 2 run 3 rm 4 done 5 held',
  QDate         int unsigned DEFAULT NULL,
  StartDate     int unsigned DEFAULT NULL       COMMENT 'first execution',
  LastStartDate int unsigned DEFAULT NULL       COMMENT 'current or last execution',
  EndDate       int unsigned DEFAULT NULL       COMMENT 'completion or removal',
  RunTime       int          DEFAULT NULL       COMMENT 'EndDate - LastStartDate',
  WallTime      int          DEFAULT NULL       COMMENT 'all executions',
  CpuTime       int          DEFAULT NULL,
  NStarts       smallint     NOT NULL DEFAULT 0,
  ExitCode      smallint     DEFAULT NULL,
  HoldReasonCode smallint    DEFAULT NULL,
  Site          varchar(64)  DEFAULT NULL,
  Host          varchar(255) DEFAULT NULL,
  NCpus         tinyint      DEFAULT NULL,
  MemoryMb      int          DEFAULT NULL,
  EventsDone    int          DEFAULT NULL       COMMENT 'reported by the job via chirp',
  EventsTime    int unsigned DEFAULT NULL       COMMENT 'time of that report',
  Updated       timestamp    NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (Schedd,ClusterId,ProcId),
  KEY Unit (RequestId,FileName),
  KEY Status (Status),
  KEY EndDate (EndDate)
) ENGINE=InnoDB DEFAULT CHARSET=latin1
""", """
CREATE TABLE IF NOT EXISTS JobRates (
  RequestConfig  varchar(333) NOT NULL,
  RequestVersion varchar(333) NOT NULL,
  RequestId      mediumint    NOT NULL          COMMENT '0 = whole campaign',
  NJobs          int          NOT NULL,
  NEvents        bigint       NOT NULL,
  SecPerEvent    double       NOT NULL          COMMENT 'median RunTime/NEvents',
  SecPerEventP90 double       NOT NULL,
  RunTimeMedian  int          NOT NULL,
  CpuEff         double       DEFAULT NULL      COMMENT 'median CpuTime/(WallTime*NCpus)',
  Updated        timestamp    NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (RequestConfig,RequestVersion,RequestId)
) ENGINE=InnoDB DEFAULT CHARSET=latin1
""" ]

COLUMNS = [ 'Schedd','ClusterId','ProcId','Owner','RequestId','RequestPy','FileName','Tag','NEvents',
            'Status','QDate','StartDate','LastStartDate','EndDate','RunTime','WallTime','CpuTime',
            'NStarts','ExitCode','HoldReasonCode','Site','Host','NCpus','MemoryMb',
            'EventsDone','EventsTime' ]

#---------------------------------------------------------------------------------------------------
def connect():
    db = MySQLdb.connect(read_default_file="/home/tier3/cmsprod/.my.cnf",read_default_group="mysql",
                         db="Bambu")
    db.autocommit(True)
    return db

def condor(cmd,since=None):
    # run condor_q or condor_history on the schedd and return the job ads
    args = [cmd,'-name',SCHEDD,'-constraint',CONSTRAINT,'-json','-attributes',','.join(ATTRS)]
    if cmd == 'condor_q':
        args.insert(1,'-allusers')
    if since is not None:
        args += ['-since','EnteredCurrentStatus < %d'%(since)]
    p = subprocess.run(args,capture_output=True,text=True,timeout=1800)
    if p.returncode != 0:
        raise RuntimeError('%s failed (%d): %s'%(cmd,p.returncode,p.stderr.strip()[:300]))
    out = p.stdout.strip()
    return json.loads(out) if out else []

def positive(ad,key):
    v = ad.get(key)
    return int(v) if isinstance(v,(int,float)) and v > 0 else None

class Resolver:
    "(config,version,dataset) -> RequestId and (DatasetId,FileName) -> NEvents, cached"
    def __init__(self,cursor):
        self.cursor = cursor
        self.requests = {}
        self.nevents = {}
    def request(self,config,version,dataset):
        if (config,version) not in self.requests:
            self.cursor.execute("select concat(DatasetProcess,'+',DatasetSetup,'+',DatasetTier),"
                                "RequestId,Requests.DatasetId from Requests join Datasets using(DatasetId)"
                                " where RequestConfig=%s and RequestVersion=%s",(config,version))
            self.requests[(config,version)] = { r[0]:(r[1],r[2]) for r in self.cursor.fetchall() }
        return self.requests[(config,version)].get(dataset)
    def events(self,datasetId,fileName):
        if datasetId not in self.nevents:
            self.cursor.execute("select FileName,NEvents from Lfns where DatasetId=%s",(datasetId,))
            self.nevents[datasetId] = dict(self.cursor.fetchall())
        return self.nevents[datasetId].get(fileName,-1)

def toRow(ad,resolver):
    # one condor job ad -> one JobAttempts row (None if it is not a Kraken job we can place)
    a = str(ad.get('Args','')).split()
    if len(a) < 8:
        return None
    (config,version,py,dataset,gpack,tag) = (a[1],a[2],a[3],a[4],a[5],a[7])
    req = resolver.request(config,version,dataset)
    if req is None:
        return None
    status = int(ad.get('JobStatus',0))
    last = positive(ad,'JobCurrentStartExecutingDate')
    end = None
    if status in FINAL:
        end = positive(ad,'CompletionDate') or positive(ad,'EnteredCurrentStatus')
    run = end-last if (end and last and end >= last) else None
    cpu = (ad.get('RemoteUserCpu') or 0) + (ad.get('RemoteSysCpu') or 0)
    host = ad.get('RemoteHost') or ad.get('LastRemoteHost')
    site = ad.get('MATCH_EXP_JOB_GLIDEIN_Site')
    exitCode = ad.get('ExitCode')
    return { 'Schedd':SCHEDD, 'ClusterId':int(ad['ClusterId']), 'ProcId':int(ad['ProcId']),
             'Owner':ad.get('Owner',''), 'RequestId':req[0], 'RequestPy':py, 'FileName':gpack,
             'Tag':tag, 'NEvents':resolver.events(req[1],gpack), 'Status':status,
             'QDate':positive(ad,'QDate'), 'StartDate':positive(ad,'JobStartDate'),
             'LastStartDate':last, 'EndDate':end, 'RunTime':run,
             'WallTime':int(ad.get('RemoteWallClockTime') or 0),
             'CpuTime':int(cpu), 'NStarts':int(ad.get('NumJobStarts') or 0),
             'ExitCode':int(exitCode) if isinstance(exitCode,(int,float)) else None,
             'HoldReasonCode':int(ad['HoldReasonCode']) if isinstance(ad.get('HoldReasonCode'),(int,float)) else None,
             'Site':site if isinstance(site,str) and not site.startswith('$$') else None,
             'Host':host[:255] if isinstance(host,str) else None,
             'NCpus':int(ad['RequestCpus']) if isinstance(ad.get('RequestCpus'),(int,float)) else None,
             'MemoryMb':int(ad['MemoryUsage']) if isinstance(ad.get('MemoryUsage'),(int,float)) else None,
             'EventsDone':int(ad['KrakenEventsDone']) if isinstance(ad.get('KrakenEventsDone'),(int,float)) else None,
             'EventsTime':positive(ad,'KrakenEventsTime') }

def upsert(cursor,rows):
    if not rows:
        return
    cols = ','.join(COLUMNS)
    marks = ','.join(['%s']*len(COLUMNS))
    updates = ','.join('%s=VALUES(%s)'%(c,c) for c in COLUMNS[3:])
    sql = 'INSERT INTO JobAttempts (%s) VALUES (%s) ON DUPLICATE KEY UPDATE %s'%(cols,marks,updates)
    for i in range(0,len(rows),1000):
        cursor.executemany(sql,[ tuple(r[c] for c in COLUMNS) for r in rows[i:i+1000] ])

#---------------------------------------------------------------------------------------------------
def create(db):
    c = db.cursor()
    for t in TABLES:
        c.execute(t)
    print(' tables JobAttempts and JobRates are in place')

def update(db,full=False):
    c = db.cursor()
    resolver = Resolver(c)
    t0 = time.time()

    # what we know about jobs that are not finished yet (to write only what changed)
    c.execute('select ClusterId,ProcId,Status,LastStartDate,NStarts,HoldReasonCode,EventsDone from JobAttempts'
              ' where Schedd=%s and Status not in (3,4)',(SCHEDD,))
    known = { (r[0],r[1]):r[2:] for r in c.fetchall() }

    # the queue: new jobs and state changes (start, hold, release, eviction)
    rows = []
    inQueue = set()
    for ad in condor('condor_q'):
        r = toRow(ad,resolver)
        if r is None:
            continue
        key = (r['ClusterId'],r['ProcId'])
        inQueue.add(key)
        if known.get(key) != (r['Status'],r['LastStartDate'],r['NStarts'],r['HoldReasonCode'],
                              r['EventsDone']):
            rows.append(r)
    nQueue = len(rows)

    # the history: jobs that left the queue (completed or removed), final values
    since = None
    if not full:
        c.execute('select max(EndDate) from JobAttempts where Schedd=%s',(SCHEDD,))
        last = c.fetchone()[0]
        since = int(last) - 3600 if last else None
    nHistory = 0
    for ad in condor('condor_history',since):
        r = toRow(ad,resolver)
        if r is None:
            continue
        rows.append(r)
        nHistory += 1
    upsert(c,rows)

    # left the queue but not (yet) in the history: keep, the next update will find them
    gone = len([ k for k in known if k not in inQueue ])
    print(' %s update: %d queue changes, %d from history, %d pending, %.1f s'\
          %(time.strftime('%F %T'),nQueue,nHistory,gone,time.time()-t0))

    # refresh the rates now and then
    c.execute('select unix_timestamp(max(Updated)) from JobRates')
    last = c.fetchone()[0]
    if last is None or time.time() - float(last) > RATES_EVERY:
        rates(db)

def rates(db):
    c = db.cursor()
    c.execute('select RequestConfig,RequestVersion,a.RequestId,a.RunTime,a.NEvents,a.CpuTime,'
              'a.WallTime,a.NCpus from JobAttempts a join Requests r using(RequestId)'
              ' where a.Status=4 and a.ExitCode=0 and a.NEvents>0 and a.RunTime>60'
              ' and a.EndDate > unix_timestamp() - %s',(RATES_DAYS*86400,))
    groups = {}
    for (config,version,rid,run,nev,cpu,wall,ncpu) in c.fetchall():
        for key in ((config,version,rid),(config,version,0)):
            groups.setdefault(key,[]).append((run,nev,cpu,wall,ncpu))
    out = []
    for (config,version,rid),jobs in groups.items():
        spe = sorted(run/nev for (run,nev,cpu,wall,ncpu) in jobs)
        eff = [ cpu/(wall*ncpu) for (run,nev,cpu,wall,ncpu) in jobs if wall and ncpu ]
        out.append((config,version,rid,len(jobs),sum(j[1] for j in jobs),statistics.median(spe),
                    spe[int(0.9*(len(spe)-1))],int(statistics.median(j[0] for j in jobs)),
                    statistics.median(eff) if eff else None))
    c.execute('delete from JobRates')
    c.executemany('insert into JobRates (RequestConfig,RequestVersion,RequestId,NJobs,NEvents,'
                  'SecPerEvent,SecPerEventP90,RunTimeMedian,CpuEff) values (%s,%s,%s,%s,%s,%s,%s,%s,%s)',out)
    print(' rates: %d requests in %d campaigns'%(len([o for o in out if o[2]]),
                                                 len([o for o in out if not o[2]])))

def rateTable(c,config,version):
    # RequestId -> (sec/event, p90 sec/event), falls back to the campaign rate
    c.execute('select RequestId,NJobs,SecPerEvent,SecPerEventP90 from JobRates'
              ' where RequestConfig=%s and RequestVersion=%s',(config,version))
    rows = { r[0]:r[1:] for r in c.fetchall() }
    campaign = rows.get(0)
    table = {}
    for rid,(n,spe,p90) in rows.items():
        table[rid] = (spe,p90) if (n >= MIN_JOBS or campaign is None) else campaign[1:]
    return table, (campaign[1:] if campaign else None)

def hours(s):
    return '%7.1f h'%(s/3600.) if s is not None else '      ?  '

def predict(db,config,version):
    c = db.cursor()
    table,campaign = rateTable(c,config,version)
    c.execute("select r.RequestId,concat(DatasetProcess,'+',DatasetSetup,'+',DatasetTier),"
              " count(l.FileName),sum(l.NEvents) from Requests r join Datasets d using(DatasetId)"
              " join Lfns l on l.DatasetId=r.DatasetId"
              " left join Files f on f.RequestId=r.RequestId and f.FileName=l.FileName"
              " where r.RequestConfig=%s and r.RequestVersion=%s and f.FileName is null"
              " group by r.RequestId",(config,version))
    remaining = c.fetchall()
    c.execute('select RequestId,count(*) from JobAttempts a join Requests r using(RequestId)'
              ' where RequestConfig=%s and RequestVersion=%s and Status=2 group by RequestId',
              (config,version))
    running = dict(c.fetchall())
    print(' %s %s: campaign rate %s s/event'%(config,version,
                                               '%.3f'%campaign[0] if campaign else 'unknown'))
    print(' %6s %9s %11s %9s %9s  dataset'%('files','events','cpu-time','running','to-go'))
    total = [0,0,0.,0]
    for (rid,dataset,nfiles,nev) in sorted(remaining,key=lambda r: -float(r[3] or 0)):
        spe = table.get(rid,campaign)
        cpu = float(nev)*spe[0] if spe and nev else None
        nrun = running.get(rid,0)
        togo = cpu/nrun if (cpu is not None and nrun) else None
        print(' %6d %9d %s %9d %s  %s'%(nfiles,nev or 0,hours(cpu),nrun,hours(togo),dataset))
        total[0] += nfiles; total[1] += int(nev or 0); total[2] += cpu or 0; total[3] += nrun
    print(' %6d %9d %s %9d %s  TOTAL'%(total[0],total[1],hours(total[2]),total[3],
                                       hours(total[2]/total[3] if total[3] else None)))

def overdue(db,factor):
    c = db.cursor()
    c.execute('select a.ClusterId,a.ProcId,a.Owner,RequestConfig,RequestVersion,a.RequestId,'
              'a.FileName,a.NEvents,a.LastStartDate,a.Site from JobAttempts a join Requests r'
              ' using(RequestId) where a.Status=2 and a.NEvents>0 and a.LastStartDate>0')
    now = time.time()
    tables = {}
    n = 0
    for (cl,pr,owner,config,version,rid,fileName,nev,start,site) in c.fetchall():
        if (config,version) not in tables:
            tables[(config,version)] = rateTable(c,config,version)
        table,campaign = tables[(config,version)]
        spe = table.get(rid,campaign)
        if not spe:
            continue
        expected = nev*spe[1]
        if now - start > factor*expected:
            n += 1
            print(' %d.%d %-8s %s:%s %s running %s, expected (p90) %s at %s'\
                  %(cl,pr,owner,config,version,fileName,hours(now-start).strip(),
                    hours(expected).strip(),site))
    print(' %d running job(s) over %.1f x the expected run time'%(n,factor))

def sites(db,config,version):
    c = db.cursor()
    c.execute('select Site,RunTime/NEvents,CpuTime/(WallTime*NCpus) from JobAttempts a'
              ' join Requests r using(RequestId) where RequestConfig=%s and RequestVersion=%s'
              ' and Status=4 and ExitCode=0 and NEvents>0 and RunTime>60',(config,version))
    groups = {}
    for (site,spe,eff) in c.fetchall():
        groups.setdefault(site or 'unknown',[]).append((float(spe),float(eff) if eff else None))
    print(' %-24s %6s %9s %7s'%('site','jobs','s/event','cpu-eff'))
    for site,v in sorted(groups.items(),key=lambda x: -len(x[1])):
        effs = [ e for (s,e) in v if e is not None ]
        print(' %-24s %6d %9.3f %7.2f'%(site,len(v),statistics.median(s for (s,e) in v),
                                         statistics.median(effs) if effs else 0))

def siteRates(c,config,version):
    # Site -> median seconds per event of successful jobs of the campaign
    c.execute('select Site,RunTime/NEvents from JobAttempts a join Requests r using(RequestId)'
              ' where RequestConfig=%s and RequestVersion=%s and Status=4 and ExitCode=0'
              ' and NEvents>0 and RunTime>60',(config,version))
    groups = {}
    for (site,spe) in c.fetchall():
        groups.setdefault(site,[]).append(float(spe))
    return { site:statistics.median(v) for site,v in groups.items() if len(v) >= MIN_JOBS }

def progress(db,config,version,dataset=None,fileName=None):
    # events processed so far by the running jobs and the expected time left
    c = db.cursor()
    table,campaign = rateTable(c,config,version)
    bySite = siteRates(c,config,version)
    sql = "select a.ClusterId,a.ProcId,a.Owner,concat(DatasetProcess,'+',DatasetSetup,'+',DatasetTier)," \
          "a.RequestId,a.FileName,a.NEvents,a.LastStartDate,a.EventsDone,a.EventsTime,a.Site" \
          " from JobAttempts a join Requests r using(RequestId) join Datasets d using(DatasetId)" \
          " where r.RequestConfig=%s and r.RequestVersion=%s and a.Status=2 and a.LastStartDate>0"
    args = [config,version]
    if dataset:
        sql += " and concat(DatasetProcess,'+',DatasetSetup,'+',DatasetTier)=%s"; args.append(dataset)
    if fileName:
        sql += ' and a.FileName=%s'; args.append(fileName)
    c.execute(sql + ' order by 4,a.FileName',args)
    now = time.time()
    rows = c.fetchall()
    current = None
    nReported = 0
    for (cl,pr,owner,ds,rid,fn,nev,start,done,dtime,site) in rows:
        if ds != current:
            current = ds
            print(' == %s'%(ds))
        elapsed = now - start
        mark = ' '
        if done is not None and dtime and dtime >= start:
            nReported += 1
            spe = (dtime - start)/done if done > 0 else None    # this job's own pace
            done = done + int((now - dtime)/spe) if spe else done
        else:
            mark = '~'
            spe = bySite.get(site) or (table.get(rid,campaign) or (None,))[0]
            done = int(elapsed/spe) if spe else None
        if done is not None and nev > 0:
            done = min(done,nev)
            left = (nev - done)*spe if spe else None
            print(' %s %d.%d %-8s %s%8d of %8d (%3d%%) running %s, left %s  %s'\
                  %(fn,cl,pr,owner,mark,done,nev,100*done/nev,hours(elapsed).strip(),
                    hours(left).strip() if left is not None else '?',site))
        else:
            print(' %s %d.%d %-8s        ? of %8d        running %s  %s'\
                  %(fn,cl,pr,owner,nev,hours(elapsed).strip(),site))
    print(' %d running job(s), %d with reported progress (~ = estimated from the site rate)'\
          %(len(rows),nReported))

def plot(db,config,version,dataset,out=None):
    # job durations of one dataset: histogram (succeeded / failed) and duration vs input events
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    c = db.cursor()
    res = Resolver(c).request(config,version,dataset)
    if res is None:
        print(' no request for %s %s %s'%(config,version,dataset))
        return
    # succeeded: the run that finished (RunTime); failed: time spent executing (WallTime)
    c.execute('select Status,ExitCode,RunTime,WallTime,NEvents from JobAttempts where RequestId=%s'
              ' and Status in (3,4)',(res[0],))
    ok,bad,okEvents = [],[],[]
    for (status,exitCode,run,wall,nev) in c.fetchall():
        if status == 4 and exitCode == 0 and run and run > 60:
            ok.append(run/3600.); okEvents.append(nev)
        elif wall and wall > 60:
            bad.append(wall/3600.)
    if not ok and not bad:
        print(' no finished jobs recorded for %s'%(dataset))
        return
    blue,orange = '#2a78d6','#eb6834'                       # categorical slots 1 and 2
    surface,ink,ink2,muted,grid = '#fcfcfb','#0b0b0b','#52514e','#898781','#e6e5e1'
    plt.rcParams.update({'font.size':10,'text.color':ink,'axes.labelcolor':ink2,
                         'xtick.color':muted,'ytick.color':muted,'axes.edgecolor':muted})
    fig,(h,sc) = plt.subplots(1,2,figsize=(12,4.8),facecolor=surface)
    for ax in (h,sc):
        ax.set_facecolor(surface)
        ax.grid(True,color=grid,linewidth=0.8); ax.set_axisbelow(True)
        for side in ('top','right'):
            ax.spines[side].set_visible(False)

    # left: histogram, stacked so the bar height is all finished attempts
    top = max(ok + bad)
    bins = [ top*i/40. for i in range(41) ]
    h.hist([ok,bad],bins=bins,stacked=True,color=[blue,orange],edgecolor=surface,linewidth=1.5,
           label=['succeeded (%d)'%len(ok),'failed or removed (%d)'%len(bad)])
    if ok:
        med = statistics.median(ok)
        h.axvline(med,color=ink2,linewidth=1.2,linestyle='--',label='median succeeded %.1f h'%med)
    h.set_xlabel('job duration [h]'); h.set_ylabel('jobs')
    h.legend(frameon=False,loc='upper right',labelcolor=ink2)
    h.set_title('Duration of finished attempts',loc='left',color=ink,fontsize=11)

    # right: duration vs input events, with the dataset's median rate as the prediction
    if ok:
        sc.scatter(okEvents,ok,s=12,color=blue,alpha=0.5,linewidths=0)
        spe = statistics.median(r*3600./n for (r,n) in zip(ok,okEvents) if n > 0)
        xmax = max(okEvents)
        sc.plot([0,xmax],[0,xmax*spe/3600.],color=ink2,linewidth=2,linestyle='--')
        sc.annotate('%.3f s/event'%spe,xy=(xmax,xmax*spe/3600.),xytext=(-4,6),
                    textcoords='offset points',ha='right',color=ink2,fontsize=9)
    sc.set_xlabel('input events'); sc.set_ylabel('job duration [h]')
    sc.set_xlim(left=0); sc.set_ylim(bottom=0)
    sc.set_title('Succeeded jobs: duration vs input events',loc='left',color=ink,fontsize=11)

    fig.suptitle('%s %s  %s'%(config,version,dataset),x=0.01,ha='left',color=ink,fontsize=12)
    fig.text(0.01,0.01,'failed jobs: total execution time; succeeded: last execution;'
             ' %s'%time.strftime('%F %H:%M'),color=muted,fontsize=8)
    fig.tight_layout(rect=(0,0.03,1,0.95))
    if out is None:
        out = 'jobs_%s_%s_%s.png'%(config,version,dataset.split('+')[0][:40])
    fig.savefig(out,dpi=110,facecolor=surface)
    print(' wrote %s (%d succeeded, %d failed)'%(out,len(ok),len(bad)))

def show(db,config,version,dataset=None,fileName=None):
    # all attempts of one dataset (optionally one file) or, without dataset, of all datasets
    c = db.cursor()
    if dataset:
        res = Resolver(c).request(config,version,dataset)
        if res is None:
            print(' no request for %s %s %s'%(config,version,dataset))
            return
        requests = { res[0]:dataset }
    else:
        c.execute("select RequestId,concat(DatasetProcess,'+',DatasetSetup,'+',DatasetTier)"
                  " from Requests join Datasets using(DatasetId)"
                  " where RequestConfig=%s and RequestVersion=%s",(config,version))
        requests = dict(c.fetchall())
    if not requests:
        print(' no requests for %s %s'%(config,version))
        return
    sql = 'select RequestId,FileName,ClusterId,ProcId,Owner,Tag,Status,ExitCode,HoldReasonCode,' \
          'NEvents,from_unixtime(LastStartDate),RunTime,NStarts,Site from JobAttempts' \
          ' where RequestId in (%s)'%(','.join(['%s']*len(requests)))
    args = list(requests)
    if fileName:
        sql += ' and FileName=%s'; args.append(fileName)
    c.execute(sql + ' order by RequestId,FileName,QDate',args)
    current = None
    for r in sorted(c.fetchall(),key=lambda r: (requests[r[0]],r[1])):
        if r[0] != current:
            current = r[0]
            print(' == %s'%(requests[current]))
        print(' %s %d.%d %-8s %s %-9s exit=%s hold=%s nev=%d start=%s run=%s starts=%d %s'\
              %(r[1],r[2],r[3],r[4],r[5],STATUS.get(r[6],r[6]),r[7],r[8],r[9],r[10],r[11],r[12],r[13]))

#---------------------------------------------------------------------------------------------------
def usage():
    print(__doc__ if __doc__ else open(sys.argv[0]).read().split('import os')[0])
    sys.exit(1)

if __name__ == '__main__':
    signal.signal(signal.SIGPIPE,signal.SIG_DFL)   # quiet when piped into head
    if len(sys.argv) < 2:
        usage()
    verb,args = sys.argv[1],sys.argv[2:]
    db = connect()
    if   verb == 'create':
        create(db)
    elif verb == 'update':
        update(db,'--full' in args)
    elif verb == 'rates':
        rates(db)
    elif verb == 'predict' and len(args) == 2:
        predict(db,*args)
    elif verb == 'overdue':
        overdue(db,float(args[0]) if args else 3.)
    elif verb == 'progress' and len(args) in (2,3,4):
        progress(db,*args)
    elif verb == 'plot' and len(args) in (3,4):
        plot(db,*args)
    elif verb == 'sites' and len(args) == 2:
        sites(db,*args)
    elif verb == 'show' and len(args) in (2,3,4):
        show(db,*args)
    else:
        usage()
