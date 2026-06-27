echo -e "\n\n########### Application Details ########### "
git log -1 --pretty=format:'%an (%ae)
%H
%s' >> git-info
cat git-info

REQUIREMENTS=./test_requirements.txt

echo "Installing pytest $REQUIREMENTS."
pip3 install --upgrade pip
pip3 install -r $REQUIREMENTS

OUT=$?
if [ $OUT -eq 0 ];then
   echo "Installed $REQUIREMENTS."
else
   echo "Failed to install $REQUIREMENTS!"
   exit 1
fi

echo

python3 -m pytest -vv --color=yes --cov-config=.coveragerc --cov=.  tests/

OUT=$?
if [ $OUT -eq 0 ];then
   echo "Unit tests passed."
else
   echo "Unit tests failed"
   exit 1
fi

python3 -m coverage xml