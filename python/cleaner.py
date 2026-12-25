#---------------------------------------------------------------------------------------------------
# Python Module File to describe a cleaner
#
# Author: C.Paus                                                                      (Jun 16, 2016)
#---------------------------------------------------------------------------------------------------
import os,sys,re,string,socket
import rex
import submitters
from task import Task

DEBUG = 0

#---------------------------------------------------------------------------------------------------
"""Class:  Cleaner(condorTask)

A given condor task can be cleaned with this tool.

Method to remove all log files of successfully completed jobs and analysis of all failed jobs and
remove the remaining condor queue entires of the held jobs.

We are assuming that most failed jobs are converted into a held jobs but also consider jobs that are
not otherwise completed to be 'failed' jobs. We collect all failed jobs and safe those log files
into our web repository for browsing. Only the last copy of the failed job is kept as repeated
failure overwrites the old failed job's log files. The held job entries in the condor queue are
removed and all failed job are resubmitted.

It should be noted that if a job succeeds all log files including the ones from earlier failures
will be removed.

"""
#---------------------------------------------------------------------------------------------------
class Cleaner:

    "The cleaner of a given condor task."

    #-----------------------------------------------------------------------------------------------
    # constructor for new creation
    #-----------------------------------------------------------------------------------------------
    def __init__(self,task):

        self.task = task
        self.localUser = os.getenv('USER')

        self.activity = os.getenv('KRAKEN_ACTIVITY')

        self.logRemoveScript = ''
        self.webRemoveScript = ''
        self.logSaveScript = ''

        self.rex = rex.Rex(self.task.scheduler.host,self.task.scheduler.user)
        # jobs of a dataset can be in any submitting account (the owner is chosen per review
        # cycle), so the job logs, reports and queue entries are cleaned in all of them
        self.accounts = [ (user,host,rex.Rex(host,user)) for (user,host) in submitters.submitters() ]

    #-----------------------------------------------------------------------------------------------
    # kill all queued jobs (running, idle, held etc.)
    #-----------------------------------------------------------------------------------------------
    def killQueued(self):

        print('\n ====  C l e a n e r -- kill queue ====')

        # run condor command to kill all queued jobs from this task
        self.removeAllJobs()

        # regenerate the request status
        self.task.request.establishState()
        
        return

    #-----------------------------------------------------------------------------------------------
    # analyze known failures
    #-----------------------------------------------------------------------------------------------
    def logCleanup(self):

        print('\n ====  C l e a n e r  ====')

        # A - take all completed jobs and remove all related logs
        self.removeCompletedLogs()

        # B - find all logs from the held and quietly failed jobs, save and generate summary
        self.saveFailedLogs()
        self.analyzeLogs()

        # C - remove all held jobs from the queue
        self.removeHeldJobs()

        # D - remove entire cache on scheduler (if dataset completed)
        self.removeCache()

        # E - other leftover directory stubs
        self.removeDirectoryStubs()

        return

    #-----------------------------------------------------------------------------------------------
    # analyze saved logs and produce a summary web page
    #-----------------------------------------------------------------------------------------------
    def analyzeLogs(self):

        cfg = self.task.request.config
        vers = self.task.request.version
        dset = self.task.request.sample.dataset

        local = os.getenv('KRAKEN_AGENTS_LOG') + '/reviewd/%s/%s/%s/README'%(cfg,vers,dset)

        print(' - analyze failed logs')
        cmd = "failedFiles.py --book=%s/%s --pattern=%s"%(cfg,vers,dset)
        if DEBUG > 0:
            print("   CMD: %s"%(cmd))
        (rc,out,err) = self.rex.executeLocalAction(cmd)
        #print(out)

        # make sure to reload this
        self.task.request.loadNFailedJobs()

        cmd = "analyzeErrors.py --config=%s --version=%s --dataset=%s >& %s"%(cfg,vers,dset,local)
        if DEBUG > 0:
            print("   CMD: %s"%(cmd))
        (rc,out,err) = self.rex.executeLocalAction(cmd)
        
        return

    #-----------------------------------------------------------------------------------------------
    # remove all log files of completed jobs or queued
    #-----------------------------------------------------------------------------------------------
    def removeCompletedLogs(self):

        cfg = self.task.request.config
        vers = self.task.request.version
        dset = self.task.request.sample.dataset

        local = os.getenv('KRAKEN_AGENTS_LOG') + '/reviewd'

        print(' - remove completed logs')

        #print(' -->>> SKIPPING')
        #return
        
        #for file,job in self.task.sample.completedJobs.iteritems():
        for (file,job) in self.task.sample.completedJobs.items():
            # we will make a lot of reference to the ID
            id = file.replace('.root','')

            cmd = 'rm -f %s/*/%s/%s/%s/*%s*\n'%(self.activity,cfg,vers,dset,id)
            self.logRemoveScript += cmd

            cmd = 'rm -f %s/%s/%s/%s/*%s*\n'%(local,cfg,vers,dset,id)
            self.webRemoveScript += cmd

        for (file,job) in self.task.sample.noCatalogJobs.items():
            # we will make a lot of reference to the ID
            id = file.replace('.root','')

            # only the logs: the job report in <activity>/data/.../<id>.empty is what checkFile
            # reads to accept an output short by the events the job skipped (TryToContinue), so
            # it has to stay until the file is cataloged (it goes with the completed jobs above)
            cmd = 'rm -f %s/logs/%s/%s/%s/*%s*\n'%(self.activity,cfg,vers,dset,id)
            self.logRemoveScript += cmd

            cmd = 'rm -f %s/%s/%s/%s/*%s*\n'%(local,cfg,vers,dset,id)
            self.webRemoveScript += cmd

        for (file,job) in self.task.sample.queuedJobs.items():
            # we will make a lot of reference to the ID
            id = file.replace('.root','')

            # only the logs: a job can finish (and return its report) after the state was taken
            cmd = 'rm -f %s/logs/%s/%s/%s/*%s*\n'%(self.activity,cfg,vers,dset,id)
            self.logRemoveScript += cmd

            cmd = 'rm -f %s/%s/%s/%s/*%s*\n'%(local,cfg,vers,dset,id)
            self.webRemoveScript += cmd

        print(' -- LogRemoval')
        if self.logRemoveScript != '':
            for (user,host,urex) in self.accounts:
                (irc,rc,out,err) = urex.executeLongAction(self.logRemoveScript)
        print(' -- WebRemoval')
        (rc,out,err) = self.rex.executeLocalLongAction(self.webRemoveScript)

        return

    #-----------------------------------------------------------------------------------------------
    # remove entire remote cache of this task
    #-----------------------------------------------------------------------------------------------
    def removeCache(self):

        print(' - trying to remove task cache')

        if len(self.task.sample.completedJobs) == len(self.task.sample.allJobs):
            print('   job is complete, remove the potentially remaining cache.')
        else:
            return

        cfg = self.task.request.config
        vers = self.task.request.version
        dset = self.task.request.sample.dataset
        if not submitters.safeName(cfg,vers,dset):
            return
        for (user,host,urex) in self.accounts:
            home = submitters.home(user,host)
            if home is None:
                continue
            cmd = "rm -rf '%s/%s/logs/%s/%s/%s'"%(home,self.activity,cfg,vers,dset)
            if DEBUG > 0:
                print("   CMD (%s): %s"%(user,cmd))
            (rc,out,err) = submitters.execute(user,host,cmd)
            if DEBUG > 0 and rc != 0:
                print(' RC: %d'%(rc))
                print(' ERR:\n%s'%(err))

        return

    #-----------------------------------------------------------------------------------------------
    # remove entire remote cache of this task
    #-----------------------------------------------------------------------------------------------
    def removeDirectoryStubs(self):

        print(' - trying to remove remaining directory stubs in storage')

        if len(self.task.sample.completedJobs) == len(self.task.sample.allJobs):
            print('   job is complete, remove the potentially remaining cache.')
        else:
            return

        cfg = self.task.request.config
        vers = self.task.request.version
        dset = self.task.request.sample.dataset

        prefix = os.getenv('KRAKEN_TMP_PREFIX')
        base = os.getenv('KRAKEN_SE_BASE')

        directory = '%s/%s/%s/%s/%s*'%(base,cfg,vers,dset,prefix)

        cmd = " removedir " + directory
        if DEBUG > 0:
            print("   CMD: %s"%(cmd))

        (rc,out,err) = self.rex.executeLocalAction(cmd)

        if DEBUG > 0 and rc != 0:
            print(' RC: %d'%(rc))
            print(' ERR:\n%s'%(err))
            print(' OUT:\n%s'%(out))

        return

    #-----------------------------------------------------------------------------------------------
    # remove all jobs of this task from the queue, in every submitting account
    #-----------------------------------------------------------------------------------------------
    def removeAllJobs(self):

        req = self.task.request
        print(' - remove all jobs: %s/%s %s (%s)'%(req.config,req.version,req.sample.dataset,req.py))
        submitters.removeJobs(req.config,req.version,req.sample.dataset,req.py,exe=True,quiet=True)

        return
    
    #-----------------------------------------------------------------------------------------------
    # remove held jobs of this task from the queue, in every submitting account
    #-----------------------------------------------------------------------------------------------
    def removeHeldJobs(self):

        req = self.task.request
        if len(req.sample.heldJobs) > 0:
            print(' - remove held jobs (n=%d)'%(len(req.sample.heldJobs)))
            submitters.removeJobs(req.config,req.version,req.sample.dataset,req.py,status='held',
                                  exe=True,quiet=True)
        else:
            print(' - no held jobs to remove')

        return

    #-----------------------------------------------------------------------------------------------
    # save the log files of the failed jobs
    #-----------------------------------------------------------------------------------------------
    def saveFailedLogs(self):

        print(' - find failed logs')

        #print(' -->>> SKIPPING')
        #return

        # make sure this is not a new workflow
        if (self.task.request.sample.isNew):
            print(" - savedFailedLogs: new workflow needs no logs saving.")
            return

        # shortcuts to relevant configuration
        cfg = self.task.request.config
        vers = self.task.request.version
        dset = self.task.request.sample.dataset
        local = os.getenv('KRAKEN_AGENTS_LOG') + '/reviewd'

        # make the directory in any case
        cmd = 'mkdir -p %s/%s/%s/%s/;'%(local,cfg,vers,dset)
        if DEBUG>0:
            print(' Mkdir: %s'%(cmd))
        (rc,out,err) = self.rex.executeLocalAction(cmd)

        # construct the script to make the tar ball (in an account without logs of this dataset
        # there is nothing to do)
        self.logSaveScript += 'cd %s/logs/%s/%s/%s || exit 0 \n pwd \n tar --ignore-failed-read --create --gzip --file %s-%s-%s.tgz'\
            %(self.activity,cfg,vers,dset,cfg,vers,dset)

        # find out whether we have held jobs == failures
        haveFailures = False
        # OLD -- for file,job in self.task.sample.heldJobs.iteritems():
        for (file,job) in self.task.sample.missingJobs.items():
            id = file.replace('.root','')
            cmd = '  \\\n  %s.{out,err}'%(id)
            self.logSaveScript += cmd
            haveFailures = True

        # no need to continue if there are no failures
        if not haveFailures:
            if DEBUG>0:
                print(' INFO - no failed jobs found.')
            return

        # the logs of the failed jobs can be in any submitting account
        tgz = '%s-%s-%s.tgz'%(cfg,vers,dset)
        for (user,host,urex) in self.accounts:

            # log saver script
            (irc,rc,out,err) = urex.executeLongAction(self.logSaveScript)
            if DEBUG>0:
                print(" CMD (%s): %s\n IRC: %s RC: %s\n OUT: \n%s\n ERR: \n%s"%\
                      (user,self.logSaveScript,irc,rc,out,err))

            # pull the tar ball over
            cmd = 'scp -q ' + user + '@' + host \
                + ':%s/logs/%s/%s/%s/%s'%(self.activity,cfg,vers,dset,tgz) \
                + ' %s/%s/%s/%s/'%(local,cfg,vers,dset)
            if DEBUG>0:
                print(' Get tar: %s'%(cmd))
            (rc,out,err) = self.rex.executeLocalAction(cmd)
            if rc != 0:                        # no logs of this dataset in this account
                continue

            cmd = 'cd %s/%s/%s/%s/\n'%(local,cfg,vers,dset) \
                + 'tar --keep-newer-files -xvzf %s\n'%(tgz) \
                + 'chmod a+r *'
            if DEBUG>0:
                print(' Untar: %s'%(cmd))
            (rc,out,err) = self.rex.executeLocalAction(cmd)

            cmd = 'rm -f %s/%s/%s/%s/%s'%(local,cfg,vers,dset,tgz)
            if DEBUG>0:
                print(' Remove local tar: %s'%(cmd))
            (rc,out,err) = self.rex.executeLocalAction(cmd)

            cmd = 'rm -f %s/logs/%s/%s/%s/%s %s'%(self.activity,cfg,vers,dset,tgz,tgz)
            if DEBUG>0:
                print(' Remove remote tar: %s'%(cmd))
            (irc,rc,out,err) = urex.executeAction(cmd)
            if DEBUG>0:
                print(" CMD: %s\n IRC: %s RC: %s\n OUT: \n%s\n ERR: \n%s"%\
                      (cmd,irc,rc,out,err))

        return
