"""Job profiles that candidates are ranked against."""
import uuid
from datetime import datetime, timezone

from boto3.dynamodb.conditions import Key

from common.analysis import extract_skills, normalize_skills
from common.aws import query_all, table, to_dynamo
from common.http import ApiError, api, current_user, parse_body, route


def _public(item):
    return {k: v for k, v in item.items() if k != "userId"}


def create_job(event):
    user = current_user(event)
    body = parse_body(event)
    title = str(body.get("title", "")).strip()
    description = str(body.get("description", "")).strip()
    if not 2 <= len(title) <= 100:
        raise ApiError(400, "Job title must be between 2 and 100 characters")
    if len(description) > 5000:
        raise ApiError(400, "Description must be 5000 characters or fewer")
    raw = body.get("requiredSkills") or []
    if isinstance(raw, str):
        raw = raw.split(",")
    if not isinstance(raw, list):
        raise ApiError(400, "requiredSkills must be a list or comma-separated text")
    skills = normalize_skills([s for s in raw if str(s).strip()][:30]) or extract_skills(description)
    try:
        min_exp = float(body.get("minExperience") or 0)
    except (TypeError, ValueError):
        raise ApiError(400, "minExperience must be a number")
    if not 0 <= min_exp <= 40:
        raise ApiError(400, "minExperience must be between 0 and 40")

    item = {
        "userId": user["uid"], "jobId": uuid.uuid4().hex, "title": title, "description": description,
        "requiredSkills": skills, "minExperience": min_exp,
        "createdAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    table("JOBS_TABLE").put_item(Item=to_dynamo(item))
    return 201, _public(item)


def list_jobs(event):
    user = current_user(event)
    items = query_all(table("JOBS_TABLE"), KeyConditionExpression=Key("userId").eq(user["uid"]))
    items.sort(key=lambda j: j.get("createdAt", ""), reverse=True)
    return {"jobs": [_public(j) for j in items]}


def delete_job(event):
    user = current_user(event)
    job_id = event["pathParameters"]["id"]
    table("JOBS_TABLE").delete_item(Key={"userId": user["uid"], "jobId": job_id})
    return {"deleted": job_id}


ROUTES = {"POST /jobs": create_job, "GET /jobs": list_jobs, "DELETE /jobs/{id}": delete_job}


@api
def lambda_handler(event, context):
    return route(event, ROUTES)
