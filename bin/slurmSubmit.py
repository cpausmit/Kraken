#!/usr/bin/env python3
#---------------------------------------------------------------------------------------------------
# slurmSubmit.py -- run a few files of a Kraken request on the SubMIT Slurm cluster.
#
# Stage 1 of the Slurm integration: a standalone tool, the agents do not know about it. Meant for
# tests (start in seconds instead of a grid queue) and for the last files of a campaign. Each
# selected file becomes one task of a Slurm job array that runs the unchanged releaseKraken.sh
# (via slurmKraken.sh), so the output lands on the Tier-2 exactly like a grid job's and is
# cataloged and counted by the usual agents.
#
# Safety: files already on storage (final, _tmp or _copy) and files queued in condor or in an
# active Slurm array of this tool are never submitted again.
#
# Examples:
#   slurmSubmit.py --config=nanodf --version=G01 --py=nano --dataset=Muon0+Run2026C-PromptReco-v1+MINIAOD --n=3
#   slurmSubmit.py ... --gpacks=ec210684-d5c9-4957-9126-fcea36bc30e9,0a1b... --exec
#   slurmSubmit.py --status
#---------------------------------------------------------------------------------------------------
import os, sys, glob, time, argparse, subprocess

def run(cmd, check=True):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if check and p.returncode != 0:
        sys.exit(f" ERROR - command failed ({p.returncode}): {cmd}\n{p.stderr.strip()}")
    return p.stdout

def remote(cmd, check=True):
    return run(f"ssh -x {USER}@{HOST} {quote(cmd)} 2> /dev/null", check)

def quote(s):
    return "'" + s.replace("'", "'\\''") + "'"

def env(name):
    value = os.getenv(name)
    if not value:
        sys.exit(f" ERROR - {name} is not set: source the Kraken setup.sh first.")
    return value

#---------------------------------------------------------------------------------------------------
parser = argparse.ArgumentParser(description='Run files of a Kraken request on Slurm (SubMIT).')
parser.add_argument('--config')
parser.add_argument('--version')
parser.add_argument('--py')
parser.add_argument('--dataset', help="Kraken dataset name, e.g. Muon0+Run2026C-PromptReco-v1+MINIAOD")
parser.add_argument('--gpacks', default='', help="comma separated file stubs to run")
parser.add_argument('--n', type=int, default=0, help="run the first N files that are not done yet")
parser.add_argument('--partition', default='submit', help="submit, tier3 or submit,tier3")
parser.add_argument('--cpus', type=int, default=int(os.getenv('KRAKEN_CONDOR_NCPUS', '2')))
parser.add_argument('--mem', default='4G')
parser.add_argument('--time', default='08:00:00')
parser.add_argument('--max-running', type=int, default=200, help="array throttle (%%)")
parser.add_argument('--exec', action='store_true', help="really submit (default: show only)")
parser.add_argument('--status', action='store_true', help="show this tool's Slurm arrays")
args = parser.parse_args()

HOST = env('KRAKEN_CONDOR_SCHEDD')
USER = env('KRAKEN_REMOTE_USER')
STAGE_ROOT = 'cms/slurm'          # relative to the home directory of USER on HOST

if args.status:
    print(remote("sacct -X -S now-7days -n --name=kraken -P "
                 "-o JobID,Partition,State,ExitCode,Elapsed,NodeList,WorkDir | "
                 "awk -F'|' '{ split($1,a,\"_\"); s[a[1]\" \"$7\" \"$3]++ } "
                 "END { for (k in s) print s[k], k }' | sort -k2", check=False) or " nothing")
    sys.exit(0)

for name in ('config', 'version', 'py', 'dataset'):
    if not getattr(args, name):
        sys.exit(f" ERROR - --{name} is required.")
if bool(args.gpacks) == bool(args.n):
    sys.exit(" ERROR - give exactly one of --gpacks or --n.")

work = env('KRAKEN_WORK')
jobs_file = f"{work}/jobs/{args.dataset}.jobs"
lfns_file = f"{work}/lfns/{args.dataset}.lfns"
for f in (jobs_file, lfns_file):
    if not os.path.exists(f):
        sys.exit(f" ERROR - missing {f}")

# all jobs of the dataset: gpack -> lfn
jobs = {}
for line in open(jobs_file):
    f = line.split()
    if len(f) >= 2:
        jobs[f[0]] = f[1]

# what is done or in flight already
path = f"{env('KRAKEN_SE_BASE')}/{args.config}/{args.version}/{args.dataset}"
done = set()
for pattern in (path, f"{path}/{env('KRAKEN_TMP_PREFIX')}*/"):
    for line in run(f"list {pattern} 2> /dev/null | grep root", check=False).splitlines():
        stub = line.split()[1].split('/')[-1]
        done.add(stub.replace('_tmp.root', '').replace('_copy.root', '').replace('.root', ''))
queued = set()
key = f" {args.config} {args.version} {args.py} {args.dataset} "
# both Kraken accounts submit to the same schedd, so one 'condor_q -all' sees all their jobs
for line in run("condor_q -all -af Args 2> /dev/null", check=False).splitlines():
    if key in f" {line} ":
        queued.add(line.split()[5])
active = remote(f"for d in $(squeue -u {USER} -h -n kraken -o %Z | sort -u); do cat $d/tasks; done",
                check=False)
queued.update(line.split()[0] for line in active.splitlines() if line.strip())

# the selection
if args.gpacks:
    wanted = [g.replace('.root', '') for g in args.gpacks.split(',') if g]
    unknown = [g for g in wanted if g not in jobs]
    if unknown:
        sys.exit(f" ERROR - not in {jobs_file}: {', '.join(unknown)}")
else:
    wanted = list(jobs)
selected, skipped = [], []
for g in wanted:
    if g in done or g in queued:
        skipped.append((g, 'done' if g in done else 'queued'))
    else:
        selected.append(g)
if args.n:
    selected = selected[:args.n]
    skipped = [s for s in skipped if args.gpacks]           # only report explicit requests

for g, why in skipped:
    print(f" SKIP   {g} ({why})")
if not selected:
    print(" INFO - nothing to submit.")
    sys.exit(0)

# the release tar ball Kraken built for this version
tarballs = glob.glob(f"{env('KRAKEN_SW')}/{args.version}/CMSSW_*/kraken_*.tgz")
if len(tarballs) != 1:
    sys.exit(f" ERROR - need exactly one kraken_*.tgz under {env('KRAKEN_SW')}/{args.version}, "
             f"found {len(tarballs)} (Kraken makes it at its first submission of this version).")
proxy = run("voms-proxy-info -p").strip()
hours = int(run("voms-proxy-info -timeleft").strip() or 0) // 3600
if hours < 12:
    sys.exit(f" ERROR - grid proxy has only {hours} h left; renew it first.")

tag = env('KRAKEN_TMP_PREFIX') + time.strftime('%y%m%d_%H%M%S')
stage = f"{STAGE_ROOT}/{args.config}/{args.version}/{args.dataset}/{tag}"
print(f" Request   : {args.config}/{args.version}/{args.py}  {args.dataset}")
print(f" Files     : {len(selected)}   (partition {args.partition}, {args.cpus} cpus, "
      f"{args.mem}, {args.time})")
print(f" Tar ball  : {tarballs[0]}")
print(f" Stage     : {USER}@{HOST}:~/{stage}")
for g in selected:
    print(f"   {g} {jobs[g]}")
if not args.exec:
    print("\n (show only -- add --exec to submit)")
    sys.exit(0)

# stage everything on the submit host (its home is visible on all Slurm nodes)
base = env('KRAKEN_BASE')
local = f"/tmp/slurmSubmit_{tag}"
os.makedirs(local)
with open(f"{local}/tasks", 'w') as f:
    f.writelines(f"{g} {jobs[g]}\n" for g in selected)
with open(f"{local}/args", 'w') as f:
    f.write(f"{env('KRAKEN_EXE')} {args.config} {args.version} {args.py} {args.dataset} {tag}\n")
remote(f"mkdir -p {stage}/logs && chmod 700 {stage}")
run(f"scp -q {local}/tasks {local}/args {base}/bin/slurmKraken.sh {base}/bin/releaseKraken.sh "
    f"{base}/bin/commonKraken.sh {tarballs[0]} {lfns_file} {proxy} {USER}@{HOST}:{stage}/")
run(f"rm -rf {local}")

home = remote("echo $HOME").strip()
cmd = (f"cd {stage} && sbatch --parsable --job-name=kraken --partition={args.partition} "
       f"--array=1-{len(selected)}%{args.max_running} --cpus-per-task={args.cpus} --mem={args.mem} "
       f"--time={args.time} --chdir={home}/{stage} --output=logs/slurm_%A_%a.log "
       f"slurmKraken.sh {home}/{stage}")
jobid = remote(cmd).strip()
print(f"\n Submitted Slurm array {jobid} with {len(selected)} task(s).")
print(f" Logs      : {USER}@{HOST}:~/{stage}/logs/<gpack>.out|.err")
