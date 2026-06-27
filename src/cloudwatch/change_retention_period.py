"""
Script for changing cloudwatch log groups retention period

"""
import os
import boto3
import logging
import time

level = os.getenv("log_level")
log_level = getattr(logging, level.upper())
logging.basicConfig(level=log_level)


class ChangeCloudwatchLogGroupsRetentionPeriod:
    def __init__(self):
        # initializing the boto3 client
        self.log_group_client = boto3.client("logs")

        self.NEW_RETENTION_PERIOD = int(os.getenv("new_retention_period"))
        self.NEVER_EXPIRE = "never expire"
        self.describe_log_groups_sleep_time = 0.2

        # initializing the counters
        self.total_log_groups = 0
        self.less_retention_period_log_groups = 0
        self.successfully_changed_log_groups = 0

    def get_log_groups(self):

        try:
            paginator = self.log_group_client.get_paginator("describe_log_groups")
            response_iterator = paginator.paginate()

            logging.info("Started fetching all log groups")
            for item in response_iterator:
                for iterator in item["logGroups"]:
                    self.total_log_groups += 1

                    retention_period = self.get_retention_period_of_log_groups(
                        iterator["logGroupName"]
                    )

                    """
                    if log group retention period is 'Never Expire' 
                    then send the log group to change_retention_policy method  
                    """
                    if retention_period == self.NEVER_EXPIRE:

                        yield iterator["logGroupName"]

                    else:
                        self.less_retention_period_log_groups += 1
                        logging.debug(
                            f"Skipping log group : {iterator['logGroupName']},"
                            f"because retention period is {retention_period} day"
                        )

            logging.info(f"Total log groups is {self.total_log_groups}")

            logging.info(
                f"Less Retention period log groups is {self.less_retention_period_log_groups}"
            )

        except Exception as Error:
            logging.error(f"Unable to fetch log groups : {Error}")

    def get_retention_period_of_log_groups(self, log_group):
        try:
            time.sleep(self.describe_log_groups_sleep_time)

            response = self.log_group_client.describe_log_groups(
                logGroupNamePrefix=log_group
            )

            """
            Checking log group retention period
            if log group not returned "retentionInDays" then log group was set to "Never Expire"
            """

            if "retentionInDays" in response["logGroups"][0]:
                retention_in_days = response["logGroups"][0]["retentionInDays"]
                return retention_in_days
            else:
                return self.NEVER_EXPIRE

        except Exception as Error:
            logging.error(
                f"Unable to get retention period of {log_group}, because of {Error}"
            )

    def change_retention_policy(self):
        log_groups = self.get_log_groups()
        while True:
            try:
                log_group = next(log_groups)

                """
                Call "put_retention_policy" API to change the retention period of cloudwatch log group
                """
                try:
                    response = self.log_group_client.put_retention_policy(
                        logGroupName=log_group,
                        retentionInDays=self.NEW_RETENTION_PERIOD,
                    )

                    self.successfully_changed_log_groups += 1
                    logging.info(
                        f" Successfully Changed retention period for log group: {log_group} to"
                        f" {self.NEW_RETENTION_PERIOD}, response: {response} "
                    )

                except Exception as Error:
                    logging.error(
                        f"Unable to change retention period for log group: {log_group}, because {Error}"
                    )

            except StopIteration:
                logging.info(
                    f"Retention Period changed for log groups is : {self.successfully_changed_log_groups}"
                )
                break


if __name__ == "__main__":
    obj = ChangeCloudwatchLogGroupsRetentionPeriod()
    obj.change_retention_policy()
