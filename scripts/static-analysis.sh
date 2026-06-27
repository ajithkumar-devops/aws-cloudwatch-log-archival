echo "Running SonarQube For Static Analysis"
if [[ "main" == "$GO_MATERIAL_BRANCH_GIT" ]]; then
  /opt/sonar-scanner/bin/sonar-scanner
fi