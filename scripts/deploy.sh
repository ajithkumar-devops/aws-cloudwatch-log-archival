#!/usr/bin/env bash

#Assume respective env role
unset AWS_SESSION_TOKEN
unset AWS_ACCESS_KEY_ID
unset AWS_SECRET_ACCESS_KEY

echo "Assumed role env variable is: $EKS_ROLE"

temp_role=$(aws sts assume-role --role-arn $EKS_ROLE --role-session-name "aws-cloudwatch-log-archival")
if [[ $? -eq 0 ]];then
   echo "Assumed role $EKS_ROLE  successfully"
else
   echo "Failed to assume role"
   exit 1
fi

export AWS_ACCESS_KEY_ID=$(echo $temp_role | jq -r .Credentials.AccessKeyId)
export AWS_SECRET_ACCESS_KEY=$(echo $temp_role | jq -r .Credentials.SecretAccessKey)
export AWS_SESSION_TOKEN=$(echo $temp_role | jq -r .Credentials.SessionToken)

#Update kube config
aws eks update-kubeconfig --name $EKS_CLUSTER --region $AWS_REGION

#Set kubectl context to application namespace
kubectl config set-context --current --namespace=devops

helm upgrade --install $APP_NAME chart/$APP_NAME -f chart/values-$ENV_NAME.yaml --set version=$GO_PIPELINE_LABEL

