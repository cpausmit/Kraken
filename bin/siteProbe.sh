#!/bin/bash
#---------------------------------------------------------------------------------------------------
# Kraken site probe payload: runs inside exactly the container a production job gets (see
# siteProbe.py) and takes seconds. If the container cannot be created the job dies before this
# script starts and the .empty output is missing, which is the failure being probed for.
#---------------------------------------------------------------------------------------------------
tag=$1
echo "host $(hostname)  site ${GLIDEIN_CMSSite:-?}  date $(date -u +%FT%TZ)"
echo "os   $(grep PRETTY /etc/os-release 2>/dev/null)"
ls /cvmfs/cms.cern.ch/cmsset_default.sh > /dev/null 2>&1 && echo "cvmfs ok" || echo "cvmfs MISSING"
echo "$(hostname)" > probe_$tag.empty
echo "probe finished OK"
exit 0
