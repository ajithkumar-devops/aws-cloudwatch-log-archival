import os
import pytest
from moto import mock_aws
import boto3
from datetime import datetime

log_group_name = "/aws/lambda/aws-cloudwatch-log-archival-unit-test"
table_name = "aws-cloudwatch-log-archival-unittest"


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


@pytest.fixture(scope="function")
def dynamodb_client(aws_credentials):
    with mock_aws():
        yield boto3.client("dynamodb")


@mock_aws()
def create_log_group(logs_client):
    response = logs_client.create_log_group(logGroupName=log_group_name)
    assert response["ResponseMetadata"]["HTTPStatusCode"] == 200

    response = logs_client.put_retention_policy(
        logGroupName=log_group_name, retentionInDays=365
    )
    assert response["ResponseMetadata"]["HTTPStatusCode"] == 200


@mock_aws()
def create_log_group_with_out_retention_period(logs_client):
    response = logs_client.create_log_group(logGroupName=log_group_name)
    assert response["ResponseMetadata"]["HTTPStatusCode"] == 200


@mock_aws()
def create_dynamodb_table(dynamodb_client):
    dynamodb_client.create_table(
        AttributeDefinitions=[
            {"AttributeName": "log_group", "AttributeType": "S"},
            {"AttributeName": "from_time", "AttributeType": "N"},
        ],
        TableName=table_name,
        BillingMode="PAY_PER_REQUEST",
        KeySchema=[
            {"AttributeName": "log_group", "KeyType": "HASH"},
            {"AttributeName": "from_time", "KeyType": "RANGE"},
        ],
    )


def test_get_timestamp():
    from src.cloudwatch.make_db_entry import DynamoDB

    obj = DynamoDB()

    current_date = datetime.now()
    modified_date = current_date.replace(year=2023, month=2)
    test_start_time, test_start_of_day = obj.get_timestamp(1, modified_date)
    assert test_start_time == 1672531200000


@pytest.mark.xfail
def test_get_timestamp_fail():
    from src.cloudwatch.make_db_entry import DynamoDB

    obj = DynamoDB()

    test_start_time, test_start_of_day = obj.get_timestamp("abc", 123)
    assert test_start_time == 1672531200000


def test_modify_log_group_name_pass():
    from src.cloudwatch.make_db_entry import DynamoDB

    obj = DynamoDB()

    result = obj.modify_log_group_name("/aws/lambda/function-name")
    assert result == "aws_lambda_function_name"


def test_modify_log_group_name_pass2():
    from src.cloudwatch.make_db_entry import DynamoDB

    obj = DynamoDB()

    result = obj.modify_log_group_name("aws/lambda/function-name")
    assert result == "aws_lambda_function_name"


@pytest.mark.xfail
def test_modify_log_group_name_fail():
    from src.cloudwatch.make_db_entry import DynamoDB

    obj = DynamoDB()

    result = obj.modify_log_group_name(123456789)
    assert result == "123456789"


def test_log_group_retention_period(logs_client):
    from src.cloudwatch.make_db_entry import DynamoDB

    obj = DynamoDB()
    create_log_group(logs_client)

    retention_in_days, creation_time = obj.get_retention_period_of_log_groups_and_creation_time(log_group_name)
    assert retention_in_days == 365


@pytest.mark.xfail
def test_log_group_retention_period_fail(logs_client):
    from src.cloudwatch.make_db_entry import DynamoDB
    obj = DynamoDB()
    create_log_group(logs_client)

    retention_in_days, creation_time = obj.get_retention_period_of_log_groups_and_creation_time(log_group_name)
    assert retention_in_days == 30


@mock_aws()
def test_log_group_no_retention_period(logs_client):
    from src.cloudwatch.make_db_entry import DynamoDB
    obj = DynamoDB()
    create_log_group_with_out_retention_period(logs_client)

    retention_in_days, creation_time = obj.get_retention_period_of_log_groups_and_creation_time(log_group_name)
    assert retention_in_days == "never expire"


@mock_aws()
@pytest.mark.xfail
def test_log_group_no_retention_period_fail(logs_client):
    from src.cloudwatch.make_db_entry import DynamoDB
    obj = DynamoDB()
    create_log_group_with_out_retention_period(logs_client)

    retention_in_days, creation_time = obj.get_retention_period_of_log_groups_and_creation_time(log_group_name)
    assert retention_in_days == "365"


@mock_aws()
def test_make_entry(dynamodb_client):
    from src.cloudwatch.make_db_entry import DynamoDB

    obj = DynamoDB()
    create_dynamodb_table(dynamodb_client)
    log_group_prefix = obj.modify_log_group_name(log_group_name)
    response = obj.make_entry(log_group_name, log_group_prefix, 123, 345, table_name)
    assert response["ResponseMetadata"]["HTTPStatusCode"] == 200


@pytest.mark.xfail
@mock_aws()
def test_make_entry_fail(dynamodb_client):
    from src.cloudwatch.make_db_entry import DynamoDB

    obj = DynamoDB()
    create_dynamodb_table(dynamodb_client)
    log_group_prefix = obj.modify_log_group_name(log_group_name)
    response = obj.make_entry(log_group_name, log_group_prefix, 123, 345, "abc")
    assert response["ResponseMetadata"]["HTTPStatusCode"] == 200
