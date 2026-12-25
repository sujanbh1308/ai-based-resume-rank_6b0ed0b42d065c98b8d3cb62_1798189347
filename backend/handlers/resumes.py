"""Resume history, detail, delete, download, ranking and dashboard statistics."""
from collections import Counter
from datetime import datetime, timedelta, timezone

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from common.analysis import match_job, normalize_skills
from common.aws import bucket, query_all, s3, table
from common.http import ApiError, api, current_user, parse_body, route

LIST_ATTRS = ["resumeId", "filename", "status", "uploadedAt", "processedAt", "name", "email", "phone", "education",
              "experienceYears", "skills", "certifications", "projects", "strengths", "weaknesses",
              "improvementSuggestions", "missingSkills", "analysisSource", "analysisModel",
              "score", "level", "insights", "errorMessage", "shortlisted"]
_HIDDEN = {"userId", "s3Key", "rawText"}


def _public(item):
    return {k: v for k, v in item.items() if k not in _HIDDEN}


def _list_items(uid, with_text=False):
    attrs = LIST_ATTRS + (["rawText"] if with_text else [])
    names = {f"#p{i}": a for i, a in enumerate(attrs)}
    return query_all(
        table("RESUMES_TABLE"),
        KeyConditionExpression=Key("userId").eq(uid),
        ProjectionExpression=", ".join(names),
        ExpressionAttributeNames=names,
    )


def _get(uid, resume_id):
    item = table("RESUMES_TABLE").get_item(Key={"userId": uid, "resumeId": resume_id}).get("Item")
    if not item:
        raise ApiError(404, "Resume not found")
    return item


def list_resumes(event):
    user = current_user(event)
    all_items = sorted(_list_items(user["uid"]), key=lambda r: r.get("uploadedAt", ""), reverse=True)
    qs = event.get("queryStringParameters") or {}
    try:
        limit = int(qs.get("limit", "100"))
    except ValueError:
        raise ApiError(400, "limit must be an integer")
    if not 1 <= limit <= 100:
        raise ApiError(400, "limit must be between 1 and 100")
    offset = 0
    if qs.get("offset"):
        try:
            offset = int(qs["offset"])
        except ValueError:
            raise ApiError(400, "offset must be an integer")
        if offset < 0:
            raise ApiError(400, "offset must be zero or greater")
    items = all_items[offset:offset + limit]
    return {"count": len(items), "total": len(all_items), "offset": offset,
            "limit": limit, "hasMore": offset + limit < len(all_items), "resumes": items}


def get_resume(event):
    user = current_user(event)
    item = _get(user["uid"], event["pathParameters"]["id"])
    out = _public(item)
    out["textPreview"] = item.get("rawText", "")[:1500]
    return out


def delete_resume(event):
    user = current_user(event)
    item = _get(user["uid"], event["pathParameters"]["id"])
    s3().delete_object(Bucket=bucket(), Key=item["s3Key"])
    table("RESUMES_TABLE").delete_item(Key={"userId": user["uid"], "resumeId": item["resumeId"]})
    return {"deleted": item["resumeId"]}


def download_url(event):
    user = current_user(event)
    item = _get(user["uid"], event["pathParameters"]["id"])
    filename = item.get("filename", "resume").replace('"', "")
    url = s3().generate_presigned_url(
        "get_object",
        Params={"Bucket": bucket(), "Key": item["s3Key"],
                "ResponseContentDisposition": f'attachment; filename="{filename}"'},
        ExpiresIn=120,
    )
    return {"url": url, "expiresIn": 120}


def _number(value, name, default=0.0):
    try:
        return float(value) if value not in (None, "") else default
    except ValueError:
        raise ApiError(400, f"{name} must be a number")


def rank(event):
    user = current_user(event)
    qs = event.get("queryStringParameters") or {}
    job = None
    if qs.get("jobId"):
        job = table("JOBS_TABLE").get_item(Key={"userId": user["uid"], "jobId": qs["jobId"]}).get("Item")
        if not job:
            raise ApiError(404, "Job not found")
    min_score = _number(qs.get("minScore"), "minScore")
    min_exp = _number(qs.get("minExperience"), "minExperience")
    must_have = normalize_skills([s for s in qs.get("skills", "").split(",") if s.strip()])
    education = str(qs.get("education", "")).strip().lower()
    search = str(qs.get("search", "")).strip().lower()

    ranked = []
    for r in _list_items(user["uid"], with_text=True):
        if r.get("status") != "PROCESSED":
            continue
        have = {s.lower() for s in r.get("skills", [])}
        if must_have and not all(s.lower() in have for s in must_have):
            continue
        if float(r.get("experienceYears", 0)) < min_exp:
            continue
        if education and education not in str(r.get("education", "")).lower():
            continue
        if search:
            haystack = " ".join([
                str(r.get("name", "")), str(r.get("email", "")),
                str(r.get("education", "")), " ".join(r.get("skills", [])),
                " ".join(r.get("certifications", [])), " ".join(r.get("projects", [])),
            ]).lower()
            if search not in haystack:
                continue
        m = match_job(r, job) if job else {"matchScore": float(r.get("score", 0)), "matched": [], "missing": []}
        if m["matchScore"] < min_score:
            continue
        row = _public(r)
        row.update(m)
        ranked.append(row)
    ranked.sort(key=lambda r: (-r["matchScore"], r.get("name", "")))
    for i, row in enumerate(ranked, 1):
        row["rank"] = i
    return {"job": _public_job(job), "count": len(ranked), "candidates": ranked}


def shortlist_resume(event):
    user = current_user(event)
    resume_id = event["pathParameters"]["id"]
    item = _get(user["uid"], resume_id)
    body = parse_body(event)
    value = body.get("shortlisted")
    if not isinstance(value, bool):
        raise ApiError(400, "shortlisted must be a boolean")
    table("RESUMES_TABLE").update_item(
        Key={"userId": user["uid"], "resumeId": resume_id},
        UpdateExpression="SET shortlisted = :value",
        ExpressionAttributeValues={":value": value},
    )
    item["shortlisted"] = value
    return {"resumeId": resume_id, "shortlisted": value}


def _public_job(job):
    return {k: v for k, v in job.items() if k != "userId"} if job else None


def stats(event):
    user = current_user(event)
    items = _list_items(user["uid"])
    done = [r for r in items if r.get("status") == "PROCESSED"]
    skills = Counter(s for r in done for s in r.get("skills", []))
    today = datetime.now(timezone.utc).date()
    days = [(today - timedelta(days=i)).isoformat() for i in range(13, -1, -1)]
    per_day = Counter(r.get("uploadedAt", "")[:10] for r in items)
    bands = Counter(r.get("level", "Fresher") for r in done)
    recent = sorted(items, key=lambda r: r.get("uploadedAt", ""), reverse=True)[:8]
    return {
        "total": len(items),
        "candidateCount": len(done),
        "processed": len(done),
        "pending": sum(1 for r in items if r.get("status") == "PENDING"),
        "failed": sum(1 for r in items if r.get("status") == "FAILED"),
        "shortlisted": sum(1 for r in items if r.get("shortlisted") is True),
        "averageScore": round(sum(float(r.get("score", 0)) for r in done) / len(done), 1) if done else 0,
        "topSkills": [{"skill": s, "count": c} for s, c in skills.most_common(10)],
        "uploadsByDay": [{"date": d, "count": per_day.get(d, 0)} for d in days],
        "levels": dict(bands),
        "recent": recent,
    }


ROUTES = {
    "GET /resumes": list_resumes,
    "GET /resumes/{id}": get_resume,
    "DELETE /resumes/{id}": delete_resume,
    "GET /resumes/{id}/download": download_url,
    "GET /rank": rank,
    "GET /stats": stats,
    "PUT /resumes/{id}/shortlist": shortlist_resume,
}


@api
def lambda_handler(event, context):
    return route(event, ROUTES)
