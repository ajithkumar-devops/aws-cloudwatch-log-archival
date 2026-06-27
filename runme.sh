#!/usr/bin/env bash


if [[ $env == "prod" ]];then
  echo "Running make_db_entry file"
  python3 src/cloudwatch/make_db_entry.py # once a month
  flag=$?

  echo "Taking Dump of dynamodb"
  current_time=$(date "+%Y-%m-%d-%H:%M:%S")

  aws dynamodb scan --table-name $dynamodb_table >> dynamodb_dump_$current_time.json

  aws s3 cp dynamodb_dump_$current_time.json $s3_URI_for_dynamodb_dumps

  echo "Dynamodb dump moved to s3 bucket "
  sleep 600

  echo "Running Main File"
  python3 src/cloudwatch/main.py # once a month
  flag=$(($flag + $?))

  echo "Main file run is completed"
fi


echo "Running change change_retention_period file"
python3 src/cloudwatch/change_retention_period.py
flag=$(($flag + $?))

echo "change_retention_period file run is completed"

if [[ $flag==0 ]];then
  echo "Cloudwatch log archival job completed successfully"
fi
