"""POST /auth/register and POST /auth/login - bcrypt password hashing and JWT issuance."""
import os
import re
import time
import uuid

import bcrypt
from botocore.exceptions import ClientError

from common.aws import table
from common.http import ApiError, api, issue_token, parse_body, route

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_dummy_hash = None


def _rounds():
    return int(os.environ.get("BCRYPT_ROUNDS", "12"))


def _public_user(item):
    return {"userId": item["userId"], "name": item["name"], "email": item["email"]}


def register(event):
    body = parse_body(event)
    name = str(body.get("name", "")).strip()
    email = str(body.get("email", "")).strip().lower()
    password = str(body.get("password", ""))

    if not 2 <= len(name) <= 80:
        raise ApiError(400, "Name must be between 2 and 80 characters")
    if len(email) > 254 or not EMAIL_RE.match(email):
        raise ApiError(400, "Enter a valid email address")
    pw = password.encode("utf-8")
    if len(pw) < 8 or len(pw) > 72:
        raise ApiError(400, "Password must be 8 to 72 characters")
    if not (re.search(r"[A-Za-z]", password) and re.search(r"\d", password)):
        raise ApiError(400, "Password must contain at least one letter and one number")

    item = {
        "email": email,
        "userId": uuid.uuid4().hex,
        "name": name,
        "passwordHash": bcrypt.hashpw(pw, bcrypt.gensalt(rounds=_rounds())).decode("ascii"),
        "createdAt": int(time.time()),
    }
    try:
        table("USERS_TABLE").put_item(Item=item, ConditionExpression="attribute_not_exists(email)")
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            raise ApiError(409, "An account with this email already exists")
        raise
    return 201, {"token": issue_token(item["userId"], email, name), "user": _public_user(item)}


def login(event):
    global _dummy_hash
    body = parse_body(event)
    email = str(body.get("email", "")).strip().lower()
    password = str(body.get("password", "")).encode("utf-8")
    if not email or not password or len(password) > 72:
        raise ApiError(401, "Invalid email or password")

    user = table("USERS_TABLE").get_item(Key={"email": email}).get("Item")
    if user is None:
        # Compare against a dummy hash so response time does not reveal which emails exist.
        if _dummy_hash is None:
            _dummy_hash = bcrypt.hashpw(b"dummy-password-1", bcrypt.gensalt(rounds=_rounds()))
        bcrypt.checkpw(password, _dummy_hash)
        raise ApiError(401, "Invalid email or password")
    if not bcrypt.checkpw(password, user["passwordHash"].encode("ascii")):
        raise ApiError(401, "Invalid email or password")
    return {"token": issue_token(user["userId"], email, user["name"]), "user": _public_user(user)}


ROUTES = {"POST /auth/register": register, "POST /auth/login": login}


@api
def lambda_handler(event, context):
    return route(event, ROUTES)
