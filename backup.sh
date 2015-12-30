#!/bin/bash
cd $HOME
find . | xargs git add -f
git commit -a -m"`date`"
git push
git gc --aggressive
