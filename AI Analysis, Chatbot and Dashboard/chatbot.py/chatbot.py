"""POST /chat - recruiter assistant that answers questions about the caller's resumes."""
from boto3.dynamodb.conditions import Key

from common.aws import query_all, table
from common.chat import answer
from common.http import ApiError, api, current_user, parse_body, route
from handlers.resumes import LIST_ATTRS


def chat(event):
    user = current_user(event)
    message = str(parse_body(event).get("message", "")).strip()
    if not message:
        raise ApiError(400, "Message is required")
    if len(message) > 500:
        raise ApiError(400, "Message must be 500 characters or fewer")
    names = {f"#p{i}": a for i, a in enumerate(LIST_ATTRS)}
    resumes = query_all(table("RESUMES_TABLE"), KeyConditionExpression=Key("userId").eq(user["uid"]),
                        ProjectionExpression=", ".join(names), ExpressionAttributeNames=names)
    jobs = query_all(table("JOBS_TABLE"), KeyConditionExpression=Key("userId").eq(user["uid"]))
    return answer(message, resumes, jobs)


ROUTES = {"POST /chat": chat}


@api
def lambda_handler(event, context):
    return route(event, ROUTES)
