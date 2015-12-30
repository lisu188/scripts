#!/bin/bash
cd $HOME
find . | xargs git add
git commit -a -m"`date`"
git push
git gc --aggressive
