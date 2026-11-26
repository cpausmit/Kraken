#!/bin/bash
book=$1
nFilesT2=`list /cms/store/user/paus/$book/*/tmp*|cut -d ' ' -f2 | wc -l`
nTodo=`fibsQueue checkFile ls | grep $book | wc -l`
nNow=`fibsQueue checkFile ls --running | grep $book | wc -l`

echo " FileT2: $nFilesT2 Todo: $nTodo Running: $nNow "
