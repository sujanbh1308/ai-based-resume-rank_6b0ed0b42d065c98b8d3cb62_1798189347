"""POST /upload-url - create a PENDING resume record and return a pre-signed S3 POST.

The browser uploads straight to S3, so the file never passes through API Gateway or Lambda.
The pre-signed POST policy pins the key, content type and a 5 MB size limit.
"""
import os
import re
import uuid
from datetime import datetime, timezone

from common.aws import bucket, s3, table, to_dynamo
from common.http import ApiError, api, current_user, parse_body, route

MAX_BYTES = 5 * 1024 * 1024
CONTENT_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def create_upload_url(event):
    user = current_user(event)
    filename = str(parse_body(event).get("filename", "")).strip()
    ext = os.path.splitext(filename)[1].lower()
    if ext not in CONTENT_TYPES:
        raise ApiError(400, "Only PDF and DOCX resumes are supported")
    body = parse_body(event)
    requested_type = str(body.get("contentType", CONTENT_TYPES[ext])).strip().lower()
    if requested_type != CONTENT_TYPES[ext]:
        raise ApiError(400, "MIME type does not match the resume file extension")
    try:
        file_size = int(body.get("fileSize", 1))
    except (TypeError, ValueError):
        raise ApiError(400, "fileSize must be a number")
    if not 1 <= file_size <= MAX_BYTES:
        raise ApiError(400, "File must be between 1 byte and 5 MB")

    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(filename))[-100:]
    resume_id = uuid.uuid4().hex
    key = f"uploads/{user['uid']}/{resume_id}/{safe_name}"
    content_type = CONTENT_TYPES[ext]

    post = s3().generate_presigned_post(
        Bucket=bucket(),
        Key=key,
        Fields={"Content-Type": content_type},
        Conditions=[{"Content-Type": content_type}, ["content-length-range", 1, MAX_BYTES]],
        ExpiresIn=300,
    )
    table("RESUMES_TABLE").put_item(Item=to_dynamo({
        "userId": user["uid"],
        "resumeId": resume_id,
        "filename": filename[:150],
        "s3Key": key,
        "status": "PENDING",
        "uploadedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }))
    return 201, {"resumeId": resume_id, "upload": post, "maxBytes": MAX_BYTES}


ROUTES = {"POST /upload-url": create_upload_url}


@api
def lambda_handler(event, context):
    return route(event, ROUTES)
