#!/bin/bash
#---------------------------------------------------------------------------------------------------
# slurmKraken.sh -- run one Kraken job as a task of a Slurm job array (see slurmSubmit.py).
#
# It rebuilds what HTCondor gives a Kraken job: a fresh directory holding commonKraken.sh, the
# release tar ball, the dataset's lfns file and the grid proxy (x509up_*), plus the environment
# (KRAKEN_EXE, KRAKEN_CONDOR_NCPUS). Then it runs the unchanged releaseKraken.sh with the usual
# eight arguments; the output reaches the Tier-2 through xrdcp exactly as from a grid job.
#
# Usage (by sbatch only): slurmKraken.sh <stage directory>
#   The stage directory holds the files above, 'args' (exe config version py dataset tag) and
#   'tasks' (one '<gpack> <lfn>' per line; line N belongs to array task N).
#---------------------------------------------------------------------------------------------------
STAGE="$1"
TASK_ID="${SLURM_ARRAY_TASK_ID:-1}"

line=`sed -n "${TASK_ID}p" $STAGE/tasks`
GPACK=`echo $line | cut -d' ' -f1`
LFN=`echo $line | cut -d' ' -f2`
read EXE CONFIG VERSION PY DATASET TAG < $STAGE/args

# one log pair per file, named like the condor logs
exec > $STAGE/logs/$GPACK.out 2> $STAGE/logs/$GPACK.err
echo " SLURM -- job ${SLURM_ARRAY_JOB_ID}_${TASK_ID} on `hostname -f` (partition $SLURM_JOB_PARTITION," \
     "cpus ${SLURM_CPUS_PER_TASK:-1}) -- $GPACK"

# a private work directory on local disk, removed at the end whatever happens
WORK=`mktemp -d ${TMPDIR:-/tmp}/kraken_${GPACK}_XXXXXX`
trap "rm -rf $WORK" EXIT
cd $WORK
cp $STAGE/commonKraken.sh $STAGE/releaseKraken.sh $STAGE/kraken_*.tgz $STAGE/*.lfns .
cp $STAGE/x509up_* . && chmod 600 x509up_*

export KRAKEN_EXE=$EXE
export KRAKEN_CONDOR_NCPUS=${SLURM_CPUS_PER_TASK:-1}
export SUBMIT_HOSTNAME=`hostname -f`

./releaseKraken.sh $EXE $CONFIG $VERSION $PY $DATASET $GPACK $LFN $TAG
rc=$?
echo " SLURM -- releaseKraken.sh exit code: $rc"
exit $rc
