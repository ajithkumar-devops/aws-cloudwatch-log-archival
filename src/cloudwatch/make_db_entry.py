import os
import time
import logging
import boto3
import datetime
from datetime import datetime as date
from dateutil.relativedelta import relativedelta

level = os.getenv("log_level")
log_level = getattr(logging, level.upper())
logging.basicConfig(level=log_level)


class DynamoDB:
    def __init__(self):
        # initializing the boto3 clients
        self.log_group_client = boto3.client("logs", region_name="us-east-1")
        self.dynamodb_client = boto3.client("dynamodb", region_name="us-east-1")

        # Getting table_name, archival months and sleep_time from env variables
        self.months = int(os.getenv("age_of_logs_to_be_archived_in_months"))
        self.table_name = os.getenv("dynamodb_table")
        self.describe_log_groups_sleep_time = float(os.getenv("fetch_log_groups_sleep_time"))
        self.RETENTION_DAYS = int(os.getenv("log_groups_retention_period"))
        self.NEVER_EXPIRE = "never expire"
        self.duration_of_logs_to_be_archived_in_months = int(os.getenv("duration_of_logs_to_be_archived_in_months"))

        # Getting from time and to time of archival months
        self.from_time, self.start_day = self.get_timestamp(self.months, date.now())
        self.to_time, self.end_day = self.get_timestamp(self.months - self.duration_of_logs_to_be_archived_in_months, date.now())

        self.archival_year = self.start_day.strftime("%Y")
        self.archival_month = self.start_day.strftime("%m")

        self.archival_year = self.start_day.strftime("%Y")
        self.archival_month = self.start_day.strftime("%m")

        # initializing the counters
        self.total_log_groups = 0
        self.less_retention_period_log_groups = 0
        self.less_creation_time_log_groups = 0
        self.api_gateway_log_groups = 0

        # Added for historical run to identify the logs in s3
        self.historical_run_log_prefix = "/1st_Jan_2022-30th_April_Dec_2023"

        logging.info(
            f"Logs will export to s3 from {self.start_day} to {self.end_day}"
        )
        logging.info(
            f"{self.start_day} epoch time is {self.from_time}"
        )
        logging.info(
            f"{self.end_day} epoch time is {self.to_time}"
        )

    @staticmethod
    def get_timestamp(log_archival_month, current_date):

        """
        log_archival_month is storing as 1 month
        start_time will store last 1st day of month 12AM epoch time
        end_time will store last next month 1st day 12AM epoch time
        example: Consider if script runs at May month then it will get April month epoch times
        start_time will store 2023-04-01 00:00:00+00:00
        end_time will store 2023-05-01 00:00:00+00:00
        we can get complete 1 month epoch time
        """

        now = current_date + relativedelta(
            months=-log_archival_month
        )
        timestamp = now.timestamp() * 1000
        past_exact_time = datetime.datetime.fromtimestamp(
            timestamp / 1000.0, tz=datetime.timezone.utc
        )
        start_of_day = past_exact_time.replace(
            day=1, hour=0, minute=0, second=0, microsecond=0
        )
        start_time = int(start_of_day.timestamp() * 1000)
        return start_time, start_of_day

    def get_log_groups(self):

        try:
            paginator = self.log_group_client.get_paginator("describe_log_groups")
            response_iterator = paginator.paginate()

            logging.info("Started fetching all log groups")
            for item in response_iterator:
                for iterator in item["logGroups"]:
                    self.total_log_groups += 1

                    retention_period, creation_time = self.get_retention_period_of_log_groups_and_creation_time(
                        iterator["logGroupName"]
                    )
                    if iterator["logGroupName"].startswith("API-Gateway"):
                        logging.info(f" Skipping the log group : {iterator['logGroupName']},"
                                     f" because API Gateway Logs were not considered to archival")
                        self.api_gateway_log_groups += 1

                    elif (retention_period == self.NEVER_EXPIRE or retention_period == self.RETENTION_DAYS) and creation_time < self.to_time:
                        yield iterator["logGroupName"]

                    elif creation_time > self.to_time:
                        logging.info(f" Skipping log group: {iterator['logGroupName']}, because creation time : {creation_time} > end time of archival : {self.to_time}")
                        self.less_creation_time_log_groups += 1

                    else:
                        logging.info(
                            f" Skipping log group : {iterator['logGroupName']}, because retention period is {retention_period}"
                        )

                        self.less_retention_period_log_groups += 1

            logging.info(f" Total log groups : {self.total_log_groups}")

            logging.info(
                f" Less Retention period log groups : {self.less_retention_period_log_groups}"
            )
            logging.info(
                f" Creation time not under to time : {self.less_creation_time_log_groups}"
            )
            logging.info(f" API Gateway Log Groups : {self.api_gateway_log_groups}")

        except Exception as Error:
            logging.error(f" Unable to fetch log groups : {Error}")

    def get_retention_period_of_log_groups_and_creation_time(self, log_group):
        try:
            time.sleep(self.describe_log_groups_sleep_time)

            response = self.log_group_client.describe_log_groups(
                logGroupNamePrefix=log_group
            )

            creation_time = response["logGroups"][0]["creationTime"]

            if "retentionInDays" in response["logGroups"][0]:
                retention_in_days = response["logGroups"][0]["retentionInDays"]
                return retention_in_days, creation_time
            else:
                return self.NEVER_EXPIRE, creation_time

        except Exception as Error:
            logging.error(
                f" Unable to get retention period of {log_group}, because of {Error}"
            )

    @staticmethod
    def modify_log_group_name(log_group_name):
        """
        ex:
        default format of aws log group is /aws/lambda/function-name
        here we are replacing "/" with "_" from the first index
        log_prefix will be aws_lambda_function_name
        """

        log_prefix = log_group_name.replace("-", "_")
        if log_prefix[0] == "/":
            log_prefix = log_prefix[1:].replace("/", "_")
        else:
            log_prefix = log_prefix.replace("/", "_")
        return log_prefix

    def main(self):
        log_groups = self.get_log_groups()
        while True:
            try:
                log_group_name = next(log_groups)

                log_prefix = self.modify_log_group_name(log_group_name)
                log_prefix = f"{log_prefix}/{self.archival_year}/{self.archival_month}"

                response = self.make_entry(log_group_name, log_prefix, self.from_time, self.to_time, self.table_name)
                logging.debug(
                    f" Made entry in db for log group : {log_group_name} with response : {response}"
                )

            except StopIteration:

                logging.info(f"Total log groups is {self.total_log_groups}")

                logging.info(
                    f"Less Retention period log groups is {self.less_retention_period_log_groups}"
                )
                logging.info(
                    f"Creation time not under to time is {self.less_creation_time_log_groups}"
                )
                break

    def make_entry(self, log_group_name, log_prefix, from_time, to_time, table_name):

        data = {
            "log_group": {"S": log_group_name},
            "from_time": {"N": str(from_time)},
            "to_time": {"N": str(to_time)},
            "log_prefix": {"S": log_prefix}
        }

        response = self.dynamodb_client.put_item(
            TableName=table_name,
            Item=data
        )
        return response


if __name__ == "__main__":
    obj = DynamoDB()
    obj.main()
