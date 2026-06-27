#!/usr/bin/env bash
echo -e "\n\n########### Application Details ########### "
git log -1 --pretty=format:'%an (%ae)
%H
%s' >> git-info
cat git-info

# Get codeartifact token
export CODEARTIFACT_AUTH_TOKEN=`aws codeartifact get-authorization-token --domain python-artifactory --domain-owner $AWS_ACCOUNT_ID --query authorizationToken --output text --region $AWS_REGION`