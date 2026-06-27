import os
import time
import logging
import boto3

level = os.getenv("log_level")
log_level = getattr(logging, level.upper())
logging.basicConfig(level=log_level)


class LogArchival:
    def __init__(self):
        # initializing the boto3 clients
        self.log_group_client = boto3.client("logs", region_name="us-east-1")
        self.dynamodb_client = boto3.client("dynamodb", region_name="us-east-1")

        # storing table_name, s3 bucket name, days, status in variables
        self.s3_bucket = os.getenv("s3_bucket")
        self.table_name = os.getenv("dynamodb_table")
        self.COMPLETE_STATUS = "COMPLETED"
        self.FAILED_STATUS = "FAILED"
        self.SLEEP_TIME = int(os.getenv("export_task_sleep_time"))

        # initializing the counters
        self.STARTED = 0
        self.FINISHED = 0
        self.FAILED = 0

        logging.debug(f"S3 bucket is {self.s3_bucket}")
        logging.debug(f"DynamoDB Table is {self.table_name}")

    def main(self):
        items = self.scan_data(self.table_name)
        while True:
            try:
                item = next(items)
                from_time, log_group, log_prefix, to_time = item.values()
                from_time = int(from_time["N"])
                log_group_name = log_group["S"]
                log_prefix = log_prefix["S"]
                to_time = int(to_time["N"])

                logging.debug(f" Started Processing for LogGroup : {log_group_name}")

                try:

                    # calling export to s3 task
                    response = self.log_group_client.create_export_task(
                        logGroupName=log_group_name,
                        fromTime=from_time,
                        to=to_time,
                        destination=self.s3_bucket,
                        destinationPrefix=log_prefix,
                    )
                    self.STARTED += 1

                    logging.info(f" Response for Log Group : {log_group_name} is {response}")

                    task_id = response["taskId"]
                    status = self.check_task_id_status(log_group_name, task_id, from_time)
                    logging.debug(f" Status for {log_group_name} is {status}")

                except Exception as Error:
                    logging.error(f" Unable to call create_export_task for log group: {log_group_name},"
                                  f"because of error {Error}")

            except StopIteration:
                logging.info(
                    f" Total Number of log groups are Started processing is : {self.STARTED}"
                )

                logging.info(
                    f" Total Number of log groups are exported to s3 bucket is : {self.FINISHED}"
                )

                if self.STARTED == self.FINISHED:
                    logging.info(
                        f" All {self.STARTED} log groups are exported successfully to S3 bucket"
                    )

                else:
                    logging.error(
                        f" {self.STARTED - self.FINISHED} log groups are not exported to s3 bucket"
                    )
                    if self.FAILED != 0:
                        logging.error(
                            f" {self.FAILED} log groups are failed to export to s3 bucket"
                        )

                break

    def call_describe_export_task(self, task_id, client, log_group_name):

        try:

            response = client.describe_export_tasks(
                taskId=task_id
            )
            status = response["exportTasks"][0]["status"]["code"]
            if status == self.COMPLETE_STATUS:
                self.FINISHED += 1
                logging.info(
                    f"Successfully exported log group : {log_group_name} logs to s3 bucket : {self.s3_bucket},"
                    f"with status as {status}"
                )
                return True, True

            elif status == self.FAILED_STATUS:
                self.FAILED += 1
                logging.error(
                    f" {log_group_name} is Failed to export to s3 with status: {status} and response: {response}")
                return True, False

            else:
                logging.debug(f"Log group : {log_group_name} is {status}")
                return False, False

        except Exception as Error:
            logging.error(
                f" Error while describing the export task for {task_id}, because; {Error} "
            )

    def check_task_id_status(self, log_group_name, task_id, from_time):
        while True:
            try:
                """
                checking the status of the export taskID for every 10 seconds
                If status is completed then stop
                else again check the status after 10 seconds
                """

                status_flag, delete_flag = self.call_describe_export_task(task_id, self.log_group_client,
                                                                          log_group_name)

                """
                Delete the entry of the log group after every successful completion. 
                """
                if delete_flag:
                    self.delete_data(
                        self.table_name,
                        log_group_name,
                        from_time
                    )

                if status_flag:
                    return True

                time.sleep(self.SLEEP_TIME)

            except Exception as Error:

                logging.error(
                    f"Unable to get status of log group : {log_group_name} taskID : {task_id} because of {Error} "
                )

    def scan_data(self, table_name):
        paginator = self.dynamodb_client.get_paginator('scan')
        response_iterator = paginator.paginate(
            TableName=table_name,
            Select='ALL_ATTRIBUTES'
        )

        for iterator in response_iterator:
            for item in iterator['Items']:
                yield item

    def delete_data(self, table_name, log_group, from_time):
        try:

            key = {
                "log_group": {"S": log_group},
                "from_time": {"N": str(from_time)}
            }

            response = self.dynamodb_client.delete_item(
                TableName=table_name,
                Key=key
            )

            logging.debug(
                f" Deleted the data for Log group : {log_group} -- response : {response}"
            )

        except Exception as Error:
            logging.error(
                f" Unable to delete the data of log group : {log_group}, because : {Error}"
            )


if __name__ == "__main__":

    obj = LogArchival()
    obj.main()
