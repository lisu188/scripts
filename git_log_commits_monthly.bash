#!/bin/bash

function usage() {
	echo "Usage: `basename $0` YYYY-MM [--all-branches] [--all-repos]"
	echo "Generates git commit description for Tax Deduction JIRA description for a given month for a given git repository and checkouted branch." 
	echo "Optional parameters:"
	echo "   --all-branches : Takes into account all branches during given month, not only actually checkouted one."
	echo "   --all-repos    : Takes into account all git repositories which can be found in the directory script was run."
	echo "Run this script inside git repository if option --all-branches was not specified."
}

if [ ! -n "$1" ]; then
	usage
	exit 0
else
	INPUT_MONTH="$1"
	shift
fi  

while [ $# -ge 1 ] 
do
key="$1"
case $key in
    --all-branches)
    ALL_BRANCHES="--all"
    ;;
    --all-repos)
    ALL_REPOS=YES
    ;;
    *)
	echo "ERROR: unrecognized option $key"
    ;;
esac
shift 
done

MONTH=$(echo $INPUT_MONTH | cut -d'-' -f 2)
YEAR=$(echo $INPUT_MONTH | cut -d'-' -f 1)
LAST_DAY=$(cal $MONTH $YEAR | egrep "28|29|30|31" | tail -1 | awk '{print $NF}')
if [ "$LAST_DAY" == "" ] || [ "$MONTH" == "" ] || [ "$YEAR" == "" ]; then
	usage
	exit 1
fi
arch=`uname -p`
if [ "$arch" == "sparc" ]; then
	SED="/project/aircrews/packages/sun/5.10/sparc/tools/sed"
else
	SED="/project/aircrews/packages/sun/5.10/x86/tools/sed"
fi

USER_COMMIT_NAME=$(finger -m $USER | head -n 1 | awk '{ print $8 ",.*" $7 }')

function log_commits_from_given_repo() {
	git log $ALL_BRANCHES --since="$YEAR-$MONTH-01 00:00:00" --until="$YEAR-$MONTH-$LAST_DAY 23:59:59" --author="$USER_COMMIT_NAME" --format="format:%H %s %b" | awk 'NF > 0' | $SED -r -e 's/([a-f0-9]{40}) ACCMC.?[0-9]+ (.*)/* \2 \n** https:\/\/git.sabre.com\/projects\/CMC\/repos\/'"$1"'\/commits\/\1/g' 
}

REPO_RESULT=
function get_repo_dir_from_current_dir() {
	RES=$(ls -d .git 2>&1)
	if [[ "$RES" =~ "not found" ]]; then
		REPO_RESULT=""
	else
		REPO_PATH=$(git rev-parse --show-toplevel)
		REPO_RESULT=`basename $REPO_PATH`
	fi
}


if [ "$ALL_REPOS" != "" ]; then
	echo 'Development Tasks'
	for dir in $(ls -d ./*)
	do
		cd $dir
		get_repo_dir_from_current_dir
		if [ "$REPO_RESULT" != "" ]; then
        	log_commits_from_given_repo $REPO_RESULT
		fi	
		cd ..
	done
else
	get_repo_dir_from_current_dir
	if [ "$REPO_RESULT" != "" ]; then
		echo 'Development Tasks'
       	log_commits_from_given_repo $REPO_RESULT
	else
		echo "Not inside any git repository."
		usage
		exit 1
	fi	
fi
