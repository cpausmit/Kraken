#---------------------------------------------------------------------------------------------------
# The accounts that submit Kraken jobs, and what has to be done once per account.
#
# All accounts submit to the same schedd (SCHEDD_HOST, submit06), but each has its own home (job
# logs in <home>/cms/logs/..., job reports in <home>/cms/data/...) and condor only lets a user
# remove its own jobs. Anything that cleans up after jobs therefore has to visit every account.
#
# The accounts are configured in setup.sh as a list of user@host, the host being where that user
# runs its condor commands (locally when it is the user running Kraken, otherwise via ssh):
#
#   export KRAKEN_SUBMITTERS="cmsprod@t3desk000.mit.edu paus@submit04.mit.edu"
#
# Without it: cmsprod@t3desk000.mit.edu and $KRAKEN_REMOTE_USER@$KRAKEN_CONDOR_SCHEDD.
#
# Jobs are identified by their Args as written by task.py:
#
#   cmsRun <config> <version> <py> <dataset> <GPACK> <lfn> <tag>
#
# Author: C.Paus                                                                (December 25, 2026)
#---------------------------------------------------------------------------------------------------
import os,subprocess,getpass

STATUS = { 'idle':1, 'running':2, 'held':5 }
NAMES = { 1:'idle', 2:'running', 3:'removed', 4:'completed', 5:'held', 6:'transferring',
          7:'suspended' }
BATCH = 500                                  # job specs per condor_rm call

_homes = {}

def submitters():
    # [(user,host), ...] of all submitting accounts, in the configured order, without duplicates
    spec = os.getenv('KRAKEN_SUBMITTERS','').split()
    if len(spec) == 0:
        spec = [ 'cmsprod@t3desk000.mit.edu' ]
        remote = os.getenv('KRAKEN_REMOTE_USER','')
        if remote != '':
            spec.append(remote + '@' + os.getenv('KRAKEN_CONDOR_SCHEDD','submit04.mit.edu'))
    result = []
    users = []
    for entry in spec:
        if '@' not in entry:
            raise ValueError(f'KRAKEN_SUBMITTERS entry is not user@host: {entry}')
        (user,host) = entry.split('@',1)
        if user not in users:
            users.append(user)
            result.append((user,host))
    return result

def owners():
    # user names of all submitting accounts
    return [ user for (user,host) in submitters() ]

def isLocal(user):
    return user == getpass.getuser()

def execute(user,host,cmd):
    # run a shell command as user (locally if that is us, else via ssh) -> (rc,out,err)
    if isLocal(user):
        args = cmd
        shell = True
    else:
        args = [ 'ssh','-x','-o','BatchMode=yes',f'{user}@{host}',cmd ]
        shell = False
    p = subprocess.run(args,shell=shell,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                       universal_newlines=True)
    return (p.returncode,p.stdout,p.stderr)

def home(user,host):
    # home directory of the account on its submit host (None if it cannot be found)
    if user not in _homes:
        (rc,out,err) = execute(user,host,'echo $HOME')
        h = out.strip()
        _homes[user] = h if rc == 0 and h.startswith('/') else None
        if _homes[user] is None:
            print(f' ERROR -- could not find the home of {user}@{host} (rc={rc}): {err.strip()}')
    return _homes[user]

def normalize(dataset):
    # accept /process/setup/tier or process+setup+tier
    if dataset.startswith('/'):
        dataset = dataset[1:].replace('/','+')
    return dataset

def safeName(*names):
    # names that go into an rm -rf: non-empty, no path separators, no ..
    return all(n != '' and '/' not in n and '..' not in n and "'" not in n for n in names)

#---------------------------------------------------------------------------------------------------
# jobs
#---------------------------------------------------------------------------------------------------
def findJobs(user,host,schedd=''):
    # all queued jobs of this user -> [(cluster,proc,status,args), ...] or None on error
    name = f'-name {schedd} ' if schedd != '' else ''
    (rc,out,err) = execute(user,host,f'condor_q {name}{user} -af ClusterId ProcId JobStatus Args')
    if rc != 0:
        print(f' ERROR -- condor_q failed for {user}@{host} (rc={rc}):\n{err}')
        return None
    jobs = []
    for line in out.split('\n'):
        f = line.split(None,3)
        if len(f) < 4:
            continue
        try:
            jobs.append((int(f[0]),int(f[1]),int(f[2]),f[3].split()))
        except ValueError:
            continue
    return jobs

def selected(args,config,version,py='',dataset='',pattern=''):
    # does a job with these Args belong to the campaign (and dataset)?
    if len(args) < 5:
        return False
    if args[1] != config or args[2] != version:
        return False
    if py != '' and args[3] != py:
        return False
    if dataset != '' and args[4] != dataset:
        return False
    if pattern != '' and pattern not in args[4]:
        return False
    return True

def jobSpecs(jobs,chosen):
    # job ids to remove; a whole cluster is given as one id when all its queued jobs are chosen
    perCluster = {}
    for (c,p,s,a) in jobs:
        perCluster[c] = perCluster.get(c,0) + 1
    chosenPerCluster = {}
    for (c,p,s,a) in chosen:
        chosenPerCluster.setdefault(c,[]).append(p)
    specs = []
    for c in sorted(chosenPerCluster):
        procs = chosenPerCluster[c]
        if len(procs) == perCluster[c]:
            specs.append(f'{c}')
        else:
            specs += [ f'{c}.{p}' for p in sorted(procs) ]
    return specs

def removeJobs(config,version,dataset='',py='',pattern='',status='all',schedd='',exe=False,
               verbose=False,quiet=False):
    # remove the matching jobs of all accounts; returns the number of jobs selected, -1 on error
    dataset = normalize(dataset)
    states = set(STATUS.values()) if status == 'all' else { STATUS[status] }
    total = 0
    error = False
    what = f'{config}/{version}' + (f' {dataset}' if dataset else '') + \
           (f' *{pattern}*' if pattern else '') + (f' py={py}' if py else '')
    if not quiet:
        print(f' Jobs of {what} ({status})')
    name = f'-name {schedd} ' if schedd != '' else ''
    for (user,host) in submitters():
        jobs = findJobs(user,host,schedd)
        if jobs is None:
            error = True
            continue
        chosen = [ j for j in jobs
                   if j[2] in states and selected(j[3],config,version,py,dataset,pattern) ]
        total += len(chosen)
        if not quiet or len(chosen) > 0:
            counts = {}
            for (c,p,s,a) in chosen:
                counts[s] = counts.get(s,0) + 1
            summary = ', '.join(f'{n} {NAMES.get(s,s)}' for s,n in sorted(counts.items()))
            print(f'   {user:<10s} {len(chosen):7d} jobs' + (f'  ({summary})' if summary else ''))
        if verbose:
            perDataset = {}
            for (c,p,s,a) in chosen:
                perDataset[a[4]] = perDataset.get(a[4],0) + 1
            for ds in sorted(perDataset):
                print(f'     {perDataset[ds]:7d}  {ds}')
        if not exe or len(chosen) == 0:
            continue
        specs = jobSpecs(jobs,chosen)
        for i in range(0,len(specs),BATCH):
            (rc,out,err) = execute(user,host,f'condor_rm {name}' + ' '.join(specs[i:i+BATCH]))
            if rc != 0:
                print(f' ERROR -- condor_rm failed for {user} (rc={rc}):\n{err}')
                error = True
        print(f'   {user:<10s} removed (marked for removal)')
    if not exe and total > 0 and not quiet:
        print(' Dry run, nothing removed (use --exec to remove).')
    return -1 if error else total

#---------------------------------------------------------------------------------------------------
# job logs and job reports
#---------------------------------------------------------------------------------------------------
def removeAccountFiles(config,version,dataset,exe=False,kinds=('logs','data')):
    # remove <home>/cms/<kind>/<config>/<version>/<dataset> in every account
    dataset = normalize(dataset)
    if not safeName(config,version,dataset):
        print(f' ERROR - refusing to remove account files for: {config}/{version}/{dataset}')
        return False
    ok = True
    for (user,host) in submitters():
        h = home(user,host)
        if h is None:
            ok = False
            continue
        dirs = [ f'{h}/cms/{kind}/{config}/{version}/{dataset}' for kind in kinds ]
        cmd = 'rm -rf ' + ' '.join(f"'{d}'" for d in dirs)
        print(f'   {user:<10s} {cmd}')
        if exe:
            (rc,out,err) = execute(user,host,cmd)
            if rc != 0:
                print(f' ERROR -- removal failed for {user} (rc={rc}):\n{err}')
                ok = False
    return ok
