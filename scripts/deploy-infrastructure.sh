#!/usr/bin/env bash

unset AWS_SESSION_TOKEN
unset AWS_ACCESS_KEY_ID
unset AWS_SECRET_ACCESS_KEY

echo "Assumed role env variable is: $ASSUMED_ROLE"

temp_role=$(aws sts assume-role --role-arn $ASSUMED_ROLE --role-session-name "aws-cloudwatch-log-archival-deploy")
if [[ $? -eq 0 ]];then
   echo "Assumed role $ASSUMED_ROLE  successfully"
else
   echo "Failed to assume role"
   exit 1
fi

export AWS_ACCESS_KEY_ID=$(echo $temp_role | jq -r .Credentials.AccessKeyId)
export AWS_SECRET_ACCESS_KEY=$(echo $temp_role | jq -r .Credentials.SecretAccessKey)
export AWS_SESSION_TOKEN=$(echo $temp_role | jq -r .Credentials.SessionToken)

log_level="info"

sam deploy \
    --template-file template.yaml \
    --stack-name $ENV_NAME-$APP_NAME \
    --capabilities CAPABILITY_NAMED_IAM  \
    --region $AWS_REGION \
    --role-arn $CFN_ROLE_ARN \
    --parameter-overrides Env=$ENV_NAME Application=$APP_NAME LogLevel=$log_level \
    --no-fail-on-empty-changeset \
    --tags \
      env=$ENV_NAME \
      dept=infra \
      Application=$APP_NAME

if [[ $? -eq 0 ]];then
   echo "Deployed Successfully"
else
   echo "Failed to deploy"
   exit 1
fi
