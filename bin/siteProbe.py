#!/usr/bin/env python3
#---------------------------------------------------------------------------------------------------
# Probe a grid site with a handful of very short jobs that get exactly the container and
# requirements of a Kraken production job (condor/req-el9.sub + condor/base.sub essentials).
#
# Motivation: on 2026-12-25 most T2_US_Nebraska worker nodes could not create the job container
# (apptainer: 'mount /dev/log ... doesn't exist in container'); the job dies within seconds, never
# writes its .empty output and is held with code 12. Broken nodes eat jobs at a high rate, so a
# probe of ~20 jobs spreads over the nodes and measures the fraction that can start at all.
#
#   siteProbe.py --submit --site=T2_US_Nebraska [--n=20]
#   siteProbe.py --check                     # evaluate all probes, write the status file
#
# Probes live in $KRAKEN_PROBE_DIR (default ~/cms/sitetest/<site>/<tag>). A probe is evaluated
# once all its jobs have left the queue, or after 12 h (idle jobs are removed then).
# Daily use (cron):  siteProbe.py --check; siteProbe.py --submit --site=T2_US_Nebraska
#---------------------------------------------------------------------------------------------------
import os, sys, re, glob, time, json, getopt, subprocess

BASE = os.getenv('KRAKEN_BASE', os.path.expanduser('~/Tools/Kraken'))
PROBE_DIR = os.getenv('KRAKEN_PROBE_DIR', os.path.expanduser('~/cms/sitetest'))
STATUS = os.path.join(PROBE_DIR, 'status.txt')
OK_FRACTION = 0.9                        # a site is healthy if this fraction of probes worked

def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)

def header():
    # the production requirements, without the site list
    lines = []
    for l in open(os.path.join(BASE, 'condor', 'req-el9.sub')):
        if l.startswith('#') or l.startswith('+DESIRED_Sites'):
            continue
        lines.append(l.rstrip('\n'))
    return '\n'.join(lines)

def submit(site, n):
    tag = time.strftime('%y%m%d_%H%M%S')
    d = os.path.join(PROBE_DIR, site, tag)
    os.makedirs(d)
    proxy = os.path.expanduser('~/tmp/x509up_u%d' % os.getuid())
    sub = header() + f'''
+DESIRED_Sites = "{site}"
universe                = vanilla
executable              = {BASE}/bin/siteProbe.sh
arguments               = {tag}_$(Process)
initialdir              = {d}
request_cpus            = 1
request_memory          = 1000
request_disk            = 1000000
should_transfer_files   = YES
when_to_transfer_output = ON_EXIT
transfer_output_files   = probe_{tag}_$(Process).empty
use_x509userproxy       = True
x509userproxy           = {proxy}
+AcctGroup              = "analysis"
+AccountingGroup        = "analysis.{os.getenv('USER')}"
+KrakenSiteProbe        = "{site}"
periodic_hold           = False
periodic_remove         = (JobStatus == 5) || (JobStatus == 1 && time() - QDate > 12*3600)
output                  = probe_$(Process).out
error                   = probe_$(Process).err
log                     = probe.log
queue {n}
'''
    open(os.path.join(d, 'probe.sub'), 'w').write(sub)
    r = sh(f'cd {d} && condor_submit probe.sub')
    m = re.search(r'submitted to cluster (\d+)', r.stdout)
    if not m:
        print(' ERROR - submission failed:\n' + r.stdout + r.stderr)
        return 1
    json.dump(dict(site=site, tag=tag, n=n, cluster=int(m.group(1)), submitted=time.time()),
              open(os.path.join(d, 'probe.json'), 'w'))
    print(f' probe {site} {tag}: {n} jobs in cluster {m.group(1)}')
    return 0

def evaluate(d):
    """(done, summary) for one probe directory, from its job event log."""
    info = json.load(open(os.path.join(d, 'probe.json')))
    log = open(os.path.join(d, 'probe.log')).read() if os.path.exists(os.path.join(d, 'probe.log')) else ''
    host, state, reason = {}, {}, {}
    for blk in log.split('...\n'):
        m = re.search(r'^(\d{3}) \(\d+\.(\d+)\.\d+\)', blk.strip(), re.M)
        if not m:
            continue
        code, proc = m.group(1), int(m.group(2))
        if code == '001':
            h = re.search(r'alias=([\w.-]+)', blk)
            host[proc] = h.group(1) if h else '?'
        elif code == '005':
            rv = re.search(r'return value (\d+)', blk)
            state[proc] = 'ok' if rv and rv.group(1) == '0' else 'fail'
        elif code == '012':
            state[proc] = 'fail'
            reason[proc] = blk.strip().split('\n')[1].strip()[:200]
        elif code == '009' and proc not in state:
            state[proc] = 'removed'
    # a removed job that had started was held first: it is a failure, already recorded
    ok = [p for p, s in state.items() if s == 'ok']
    fail = [p for p, s in state.items() if s == 'fail']
    left = info['n'] - len(state)
    done = left == 0 or time.time() - info['submitted'] > 13 * 3600
    # an OK output must also really have arrived
    ok = [p for p in ok if glob.glob(os.path.join(d, f'probe_*_{p}.empty'))]
    bad_nodes = sorted({host.get(p, '?') for p in fail})
    why = ''
    for p in fail:
        e = os.path.join(d, f'probe_{p}.err')
        if os.path.exists(e):
            f = [l for l in open(e) if 'FATAL' in l]
            if f:
                why = f[0].strip()[:200]
                break
    if not why and reason:
        why = next(iter(reason.values()))
    ran = len(ok) + len(fail)
    frac = len(ok) / ran if ran else float('nan')
    verdict = ('no job ran' if ran == 0 else 'HEALTHY' if frac >= OK_FRACTION else 'BROKEN')
    return done, dict(site=info['site'], tag=info['tag'], n=info['n'], ok=len(ok),
                      fail=len(fail), not_run=left, fraction=frac, verdict=verdict,
                      bad_nodes=bad_nodes, reason=why)

def check():
    rows = []
    for pj in sorted(glob.glob(os.path.join(PROBE_DIR, '*', '*', 'probe.json'))):
        d = os.path.dirname(pj)
        done, s = evaluate(d)
        s['done'] = done
        rows.append(s)
    latest = {}
    for s in rows:
        latest[s['site']] = s                 # sorted by tag, so the last one wins
    out = [time.strftime('# site probes, %Y-%m-%d %H:%M %Z')]
    for site, s in sorted(latest.items()):
        out.append(f"{site:20s} {s['tag']}  {s['verdict']:10s} ok {s['ok']:3d}  fail {s['fail']:3d}"
                   f"  not run {s['not_run']:3d}" + ('' if s['done'] else '  (still running)'))
        if s['fail']:
            out.append(f"{'':20s}   failing nodes: {' '.join(s['bad_nodes'])}")
            out.append(f"{'':20s}   reason: {s['reason']}")
    open(STATUS, 'w').write('\n'.join(out) + '\n')
    print('\n'.join(out))
    return 0

def main():
    opts, _ = getopt.getopt(sys.argv[1:], '', ['submit', 'check', 'site=', 'n=', 'help'])
    o = dict(opts)
    if '--help' in o or not ('--submit' in o or '--check' in o):
        print(__doc__ if __doc__ else open(sys.argv[0]).read().split('import os')[0])
        return 0
    if '--check' in o:
        check()
    if '--submit' in o:
        return submit(o.get('--site', 'T2_US_Nebraska'), int(o.get('--n', 20)))
    return 0

if __name__ == '__main__':
    sys.exit(main())
