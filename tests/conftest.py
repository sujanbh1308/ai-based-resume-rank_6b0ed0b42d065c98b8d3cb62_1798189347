import json
import os

import pytest

os.environ.update({
    "AWS_ACCESS_KEY_ID": "test", "AWS_SECRET_ACCESS_KEY": "test", "AWS_DEFAULT_REGION": "ap-south-1",
    "AWS_REGION": "ap-south-1", "USERS_TABLE": "users", "RESUMES_TABLE": "resumes", "JOBS_TABLE": "jobs",
    "BUCKET_NAME": "resume-test-bucket", "JWT_SECRET": "x" * 48, "BCRYPT_ROUNDS": "4",
})

import boto3  # noqa: E402
from moto import mock_aws  # noqa: E402

from common import aws  # noqa: E402


@pytest.fixture
def cloud():
    """Fresh mocked DynamoDB tables and S3 bucket for every test."""
    with mock_aws():
        aws.reset_clients()
        ddb = boto3.client("dynamodb", region_name="ap-south-1")
        ddb.create_table(TableName="users", BillingMode="PAY_PER_REQUEST",
                         AttributeDefinitions=[{"AttributeName": "email", "AttributeType": "S"}],
                         KeySchema=[{"AttributeName": "email", "KeyType": "HASH"}])
        for name, sk in (("resumes", "resumeId"), ("jobs", "jobId")):
            ddb.create_table(TableName=name, BillingMode="PAY_PER_REQUEST",
                             AttributeDefinitions=[{"AttributeName": "userId", "AttributeType": "S"},
                                                   {"AttributeName": sk, "AttributeType": "S"}],
                             KeySchema=[{"AttributeName": "userId", "KeyType": "HASH"},
                                        {"AttributeName": sk, "KeyType": "RANGE"}])
        boto3.client("s3", region_name="ap-south-1").create_bucket(
            Bucket="resume-test-bucket", CreateBucketConfiguration={"LocationConstraint": "ap-south-1"})
        yield
        aws.reset_clients()


def make_event(route_key, body=None, token=None, qs=None, params=None):
    return {
        "routeKey": route_key,
        "headers": {"authorization": f"Bearer {token}"} if token else {},
        "body": json.dumps(body) if body is not None else None,
        "queryStringParameters": qs,
        "pathParameters": params,
    }


@pytest.fixture
def call():
    def _call(handler, route_key, **kw):
        res = handler.lambda_handler(make_event(route_key, **kw), None)
        return res["statusCode"], json.loads(res["body"])
    return _call
