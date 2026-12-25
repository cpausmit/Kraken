#!/usr/bin/python
#---------------------------------------------------------------------------------------------------
# Remove the condor jobs of a campaign (config/version), optionally of one dataset, for all Kraken
# submitting accounts: cmsprod and $KRAKEN_REMOTE_USER. Both end up on the same schedd (submit06),
# but a user can only remove its own jobs, so the removal is done once per account (locally when
# it is the account running this script, otherwise with ssh to the account's submit host).
#
# Jobs are identified by their Args as written by python/task.py:
#
#   cmsRun <config> <version> <py> <dataset> <GPACK> <lfn> <tag>
#
# and matched on the exact fields, not on substrings. Without --exec only a summary is shown.
#
# Author: C.Paus                                                                (December 25, 2026)
#---------------------------------------------------------------------------------------------------
import os,sys,getopt,subprocess,getpass

STATUS = { 'idle':1, 'running':2, 'held':5 }
NAMES = { 1:'idle', 2:'running', 3:'removed', 4:'completed', 5:'held', 6:'transferring',
          7:'suspended' }
BATCH = 500                                  # job specs per condor_rm call

def accounts():
    # (user, host) for every submitting account, without duplicates
    remote = os.getenv('KRAKEN_REMOTE_USER','paus')
    host = os.getenv('KRAKEN_CONDOR_SCHEDD','submit04.mit.edu')
    result = [ ('cmsprod','t3desk000.mit.edu') ]
    if remote != 'cmsprod':
        result.append((remote,host))
    return result

def execute(user,host,cmd):
    # run a shell command as user (locally if that is us, else via ssh) -> (rc,out,err)
    if user == getpass.getuser():
        args = cmd
        shell = True
    else:
        args = [ 'ssh','-x','-o','BatchMode=yes',f'{user}@{host}',cmd ]
        shell = False
    p = subprocess.run(args,shell=shell,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                       universal_newlines=True)
    return (p.returncode,p.stdout,p.stderr)

def normalize(dataset):
    # accept /process/setup/tier or process+setup+tier
    if dataset.startswith('/'):
        dataset = dataset[1:].replace('/','+')
    return dataset

def findJobs(user,host,schedd):
    # all queued jobs of this user -> list of (cluster,proc,status,args)
    name = f'-name {schedd} ' if schedd != '' else ''
    cmd = f'condor_q {name}{user} -af ClusterId ProcId JobStatus Args'
    (rc,out,err) = execute(user,host,cmd)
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

def selected(args,config,version,py,dataset,pattern):
    # does this job belong to the requested campaign (and dataset)?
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
               verbose=False):
    # remove the matching jobs of all accounts, return the number of jobs selected (or -1 on error)
    dataset = normalize(dataset)
    states = set(STATUS.values()) if status == 'all' else { STATUS[status] }
    total = 0
    error = False
    what = f'{config}/{version}' + (f' {dataset}' if dataset else '') + \
           (f' *{pattern}*' if pattern else '') + (f' py={py}' if py else '')
    print(f' Jobs of {what} ({status})')
    for (user,host) in accounts():
        jobs = findJobs(user,host,schedd)
        if jobs is None:
            error = True
            continue
        chosen = [ j for j in jobs if j[2] in states and selected(j[3],config,version,py,dataset,pattern) ]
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
        total += len(chosen)
        if not exe or len(chosen) == 0:
            continue
        specs = jobSpecs(jobs,chosen)
        name = f'-name {schedd} ' if schedd != '' else ''
        for i in range(0,len(specs),BATCH):
            (rc,out,err) = execute(user,host,f'condor_rm {name}' + ' '.join(specs[i:i+BATCH]))
            if rc != 0:
                print(f' ERROR -- condor_rm failed for {user} (rc={rc}):\n{err}')
                error = True
        print(f'   {user:<10s} removed (marked for removal)')
    if not exe and total > 0:
        print(' Dry run, nothing removed (use --exec to remove).')
    return -1 if error else total

def removeAccountFiles(config,version,dataset,exe=False):
    # remove the job logs and job reports of a dataset in every submitting account:
    # <home>/cms/logs/<config>/<version>/<dataset> and <home>/cms/data/... (see python/task.py)
    dataset = normalize(dataset)
    if '' in (config,version,dataset) or '/' in config+version+dataset or '..' in dataset:
        print(f' ERROR - refusing to remove account files for: {config}/{version}/{dataset}')
        return False
    ok = True
    for (user,host) in accounts():
        (rc,out,err) = execute(user,host,'echo $HOME')
        home = out.strip()
        if rc != 0 or not home.startswith('/'):
            print(f' ERROR -- could not find the home of {user}@{host} (rc={rc}):\n{err}')
            ok = False
            continue
        dirs = [ f'{home}/cms/{kind}/{config}/{version}/{dataset}' for kind in ('logs','data') ]
        cmd = 'rm -rf ' + ' '.join(f"'{d}'" for d in dirs)
        print(f'   {user:<10s} {cmd}')
        if exe:
            (rc,out,err) = execute(user,host,cmd)
            if rc != 0:
                print(f' ERROR -- removal failed for {user} (rc={rc}):\n{err}')
                ok = False
    return ok

#===================================================================================================
# Main starts here
#===================================================================================================
usage  = "\n"
usage += " Usage: removeJobs.py  --config=<name>          # ex. nanoao\n"
usage += "                       --version=<name>         # ex. 535\n"
usage += "                     [ --dataset=<name> ]       # /P/S/T or P+S+T, exact match\n"
usage += "                     [ --pattern=<text> ]       # substring of the dataset name\n"
usage += "                     [ --py=<name> ]            # ex. nano\n"
usage += "                     [ --status=all|idle|running|held ]\n"
usage += "                     [ --schedd=<host> ]        # default: the condor default (submit06)\n"
usage += "                     [ --verbose ]              # counts per dataset\n"
usage += "                     [ --exec ]                 # without it: dry run\n"
usage += "                     [ --help ]\n\n"

if __name__ == "__main__":
    valid = ['config=','version=','dataset=','pattern=','py=','status=','schedd=','verbose','exec',
             'help']
    try:
        opts, args = getopt.getopt(sys.argv[1:], "", valid)
    except getopt.GetoptError as ex:
        print(usage)
        print(str(ex))
        sys.exit(1)

    config = ''
    version = ''
    dataset = ''
    pattern = ''
    py = ''
    status = 'all'
    schedd = ''
    verbose = False
    exe = False
    for opt, arg in opts:
        if opt == "--help":
            print(usage)
            sys.exit(0)
        if opt == "--config":
            config = arg
        if opt == "--version":
            version = arg
        if opt == "--dataset":
            dataset = arg
        if opt == "--pattern":
            pattern = arg
        if opt == "--py":
            py = arg
        if opt == "--status":
            status = arg
        if opt == "--schedd":
            schedd = arg
        if opt == "--verbose":
            verbose = True
        if opt == "--exec":
            exe = True

    if config == '' or version == '':
        print(' ERROR - config and version are required.')
        print(usage)
        sys.exit(1)
    if status != 'all' and status not in STATUS:
        print(f' ERROR - unknown status: {status}')
        print(usage)
        sys.exit(1)

    n = removeJobs(config,version,dataset,py,pattern,status,schedd,exe,verbose)
    sys.exit(1 if n < 0 else 0)
