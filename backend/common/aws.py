"""Cached boto3 clients and small DynamoDB helpers."""
import functools
import json
import os
from decimal import Decimal

import boto3
from botocore.config import Config


@functools.lru_cache(maxsize=1)
def _dynamodb():
    return boto3.resource("dynamodb")


@functools.lru_cache(maxsize=1)
def s3():
    # Regional endpoint + SigV4 so pre-signed URLs work from the browser without redirects.
    region = os.environ.get("AWS_REGION", "ap-south-1")
    return boto3.client(
        "s3",
        region_name=region,
        config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}),
    )


def reset_clients():
    """Used by tests so each test gets clients bound to its own mocked AWS."""
    _dynamodb.cache_clear()
    s3.cache_clear()


def table(env_var):
    return _dynamodb().Table(os.environ[env_var])


def bucket():
    return os.environ["BUCKET_NAME"]


def to_dynamo(obj):
    """DynamoDB rejects Python floats; round-trip through JSON to get Decimals."""
    return json.loads(json.dumps(obj), parse_float=Decimal)


def query_all(tbl, **kwargs):
    items = []
    while True:
        resp = tbl.query(**kwargs)
        items.extend(resp.get("Items", []))
        last = resp.get("LastEvaluatedKey")
        if not last:
            return items
        kwargs["ExclusiveStartKey"] = last


def update_attrs(tbl, key, attrs, remove=(), condition=None):
    """SET the given attributes (and REMOVE others). All names are aliased to dodge reserved words."""
    names, values, sets, removes = {}, {}, [], []
    for i, (attr, value) in enumerate(attrs.items()):
        names[f"#a{i}"] = attr
        values[f":v{i}"] = value
        sets.append(f"#a{i} = :v{i}")
    for j, attr in enumerate(remove):
        names[f"#r{j}"] = attr
        removes.append(f"#r{j}")
    expr = "SET " + ", ".join(sets)
    if removes:
        expr += " REMOVE " + ", ".join(removes)
    kwargs = dict(Key=key, UpdateExpression=expr, ExpressionAttributeNames=names,
                  ExpressionAttributeValues=to_dynamo(values))
    if condition:
        kwargs["ConditionExpression"] = condition
    return tbl.update_item(**kwargs)
