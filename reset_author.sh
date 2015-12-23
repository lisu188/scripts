#!/bin/bash
git filter-branch --commit-filter '
                GIT_COMMITTER_NAME="Lis, Andrzej";
                GIT_AUTHOR_NAME="Lis, Andrzej";
                GIT_COMMITTER_EMAIL="andrzej.lis3@gmail.com";
                GIT_AUTHOR_EMAIL="andrzej.lis3@gmail.com";
                git commit-tree "$@";' HEAD
