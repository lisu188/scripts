#!/bin/bash
cd $HOME
git add .
git commit -a -m"`date`"
git push
git gc --aggressive
