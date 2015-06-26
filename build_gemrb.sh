#!/bin/bash
cd ~/git/gemrb
git pull
cd ~/git/gemrb-build
rm -rf *
cmake ../gemrb
make -j5
