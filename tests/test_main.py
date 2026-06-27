import os
import pytest
import boto3
from botocore.stub import Stubber
from moto import mock_aws

from src.cloudwatch.main import LogArchival

obj = LogArchival()


describe_export_task_complete_description = {
    "exportTasks": [
        {
            "taskId": "679eb156-49b9-415e-acf4-62a94535b37a",
            "logGroupName": "abc",
            "from": 1640995200000,
            "to": 1682899200000,
            "destination": "prod-cloudwatch-logs-archival",
            "destinationPrefix": "abc",
            "status": {"code": "COMPLETED", "message": "Started successfully"},
            "executionInfo": {"creationTime": 1685368154643},
        }
    ],
    "ResponseMetadata": {
        "RequestId": "315435bd-29e6-4c2c-8773-7d5939fecbcd",
        "HTTPStatusCode": 200,
        "HTTPHeaders": {
            "x-amzn-requestid": "315435bd-29e6-4c2c-8773-7d5939fecbcd",
            "content-type": "application/x-amz-json-1.1",
            "content-length": "460",
            "date": "Mon, 29 May 2023 14:54:37 GMT",
        },
        "RetryAttempts": 0,
    },
}

describe_export_task_running_description = {
    "exportTasks": [
        {
            "taskId": "679eb156-49b9-415e-acf4-62a94535b37a",
            "logGroupName": "abc",
            "from": 1640995200000,
            "to": 1682899200000,
            "destination": "prod-cloudwatch-logs-archival",
            "destinationPrefix": "abc",
            "status": {"code": "RUNNING", "message": "Started successfully"},
            "executionInfo": {"creationTime": 1685368154643},
        }
    ],
    "ResponseMetadata": {
        "RequestId": "315435bd-29e6-4c2c-8773-7d5939fecbcd",
        "HTTPStatusCode": 200,
        "HTTPHeaders": {
            "x-amzn-requestid": "315435bd-29e6-4c2c-8773-7d5939fecbcd",
            "content-type": "application/x-amz-json-1.1",
            "content-length": "460",
            "date": "Mon, 29 May 2023 14:54:37 GMT",
        },
        "RetryAttempts": 0,
    },
}

describe_export_task_failed_description = {
    "exportTasks": [
        {
            "taskId": "679eb156-49b9-415e-acf4-62a94535b37a",
            "logGroupName": "abc",
            "from": 1640995200000,
            "to": 1682899200000,
            "destination": "prod-cloudwatch-logs-archival",
            "destinationPrefix": "abc",
            "status": {"code": "FAILED", "message": "Failed"},
            "executionInfo": {"creationTime": 1685368154643},
        }
    ],
    "ResponseMetadata": {
        "RequestId": "315435bd-29e6-4c2c-8773-7d5939fecbcd",
        "HTTPStatusCode": 200,
        "HTTPHeaders": {
            "x-amzn-requestid": "315435bd-29e6-4c2c-8773-7d5939fecbcd",
            "content-type": "application/x-amz-json-1.1",
            "content-length": "460",
            "date": "Mon, 29 May 2023 14:54:37 GMT",
        },
        "RetryAttempts": 0,
    },
}


@pytest.fixture(scope="function")
def aws_credentials():
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_SECURITY_TOKEN"] = "testing"
    os.environ["AWS_SESSION_TOKEN"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = "us-east-1"


@pytest.fixture(scope="function")
def logs_client(aws_credentials):
    with mock_aws():
        yield boto3.client("logs", region_name="us-east-1")


def test_describe_export_task_complete(logs_client):

    stubber = Stubber(logs_client)
    stubber.add_response("describe_export_tasks", describe_export_task_complete_description)
    task_id = describe_export_task_complete_description["exportTasks"][0]["taskId"]
    print(task_id)

    with stubber:
        status_flag, delete_flag = obj.call_describe_export_task(task_id, logs_client, "abc")
        print(status_flag, delete_flag)
    assert status_flag == True and delete_flag == True

@pytest.mark.xfail
def test_describe_export_task_complete_fail(logs_client):

    stubber = Stubber(logs_client)
    stubber.add_response("describe_export_tasks", describe_export_task_complete_description)
    task_id = describe_export_task_complete_description["exportTasks"][0]["taskId"]

    with stubber:
        status_flag, delete_flag = obj.call_describe_export_task(task_id, logs_client, "abc")
        print(status_flag, delete_flag)
    assert status_flag == True and delete_flag == False


def test_describe_export_task_failed(logs_client):
    stubber = Stubber(logs_client)
    stubber.add_response("describe_export_tasks", describe_export_task_failed_description)
    task_id = describe_export_task_failed_description["exportTasks"][0]["taskId"]

    with stubber:
        status_flag, delete_flag = obj.call_describe_export_task(task_id, logs_client, "abc")

    print(status_flag, delete_flag)
    assert status_flag == True and delete_flag == False

@pytest.mark.xfail
def test_describe_export_task_failed_fail(logs_client):
    stubber = Stubber(logs_client)
    stubber.add_response("describe_export_tasks", describe_export_task_failed_description)
    task_id = describe_export_task_failed_description["exportTasks"][0]["taskId"]

    with stubber:
        status_flag, delete_flag = obj.call_describe_export_task(task_id, logs_client, "abc")

    print(status_flag, delete_flag)
    assert status_flag == True and delete_flag == True

def test_describe_export_task_running(logs_client):
    stubber = Stubber(logs_client)
    stubber.add_response("describe_export_tasks", describe_export_task_running_description)
    task_id = describe_export_task_running_description["exportTasks"][0]["taskId"]

    with stubber:
        status_flag, delete_flag = obj.call_describe_export_task(task_id, logs_client, "abc")

    print(status_flag, delete_flag)
    assert status_flag == False and delete_flag == False

@pytest.mark.xfail
def test_describe_export_task_running_fail(logs_client):
    stubber = Stubber(logs_client)
    stubber.add_response("describe_export_tasks", describe_export_task_running_description)
    task_id = describe_export_task_running_description["exportTasks"][0]["taskId"]

    with stubber:
        status_flag, delete_flag = obj.call_describe_export_task(task_id, logs_client)

    print(status_flag, delete_flag)

    assert status_flag == False and delete_flag == True
