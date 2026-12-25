#!/usr/bin/python
#---------------------------------------------------------------------------------------------------
# Remove the condor jobs of a campaign (config/version), optionally of one dataset, for all Kraken
# submitting accounts ($KRAKEN_SUBMITTERS, see python/submitters.py). They all end up on the same
# schedd (submit06), but a user can only remove its own jobs, so the removal is done once per
# account (locally when it is the account running this script, otherwise with ssh).
#
# Jobs are identified by their Args as written by python/task.py:
#
#   cmsRun <config> <version> <py> <dataset> <GPACK> <lfn> <tag>
#
# and matched on the exact fields, not on substrings. Without --exec only a summary is shown.
#
# Author: C.Paus                                                                (December 25, 2026)
#---------------------------------------------------------------------------------------------------
import sys,getopt
from submitters import removeJobs,STATUS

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
