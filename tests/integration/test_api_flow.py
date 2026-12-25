"""End-to-end backend flow against moto-mocked DynamoDB and S3 (handlers are invoked like API Gateway would)."""
import boto3
from conftest import make_event

from handlers import auth, chatbot, jobs, parser, resumes, upload
from sample_data import RESUMES, make_docx, make_pdf

PW = "Str0ngPass1"


def signup(call, email="ann@example.com", name="Ann Lee"):
    status, body = call(auth, "POST /auth/register", body={"name": name, "email": email, "password": PW})
    assert status == 201, body
    return body["token"]


def upload_resume(call, token, filename, data):
    status, body = call(upload, "POST /upload-url", token=token, body={"filename": filename})
    assert status == 201, body
    key = [f for f in body["upload"]["fields"].items() if f[0] == "key"][0][1]
    # Pre-signed POST goes browser -> S3; here we put the object directly and fire the S3 trigger.
    boto3.client("s3", region_name="ap-south-1").put_object(Bucket="resume-test-bucket", Key=key, Body=data)
    parser.lambda_handler({"Records": [{"s3": {"bucket": {"name": "resume-test-bucket"}, "object": {"key": key}}}]}, None)
    return body["resumeId"], body


def test_registration_and_login_rules(cloud, call):
    signup(call)
    assert call(auth, "POST /auth/register", body={"name": "Ann", "email": "ann@example.com", "password": PW})[0] == 409
    assert call(auth, "POST /auth/register", body={"name": "A", "email": "bad", "password": PW})[0] == 400
    assert call(auth, "POST /auth/register", body={"name": "Bob", "email": "b@x.io", "password": "short"})[0] == 400
    assert call(auth, "POST /auth/register", body={"name": "Bob", "email": "b@x.io", "password": "onlyletters"})[0] == 400
    status, body = call(auth, "POST /auth/login", body={"email": "ANN@example.com", "password": PW})
    assert status == 200 and body["token"] and "passwordHash" not in str(body)
    assert call(auth, "POST /auth/login", body={"email": "ann@example.com", "password": "wrong"})[0] == 401
    assert call(auth, "POST /auth/login", body={"email": "nobody@example.com", "password": PW})[0] == 401
    item = boto3.resource("dynamodb", region_name="ap-south-1").Table("users").get_item(Key={"email": "ann@example.com"})["Item"]
    assert item["passwordHash"].startswith("$2b$") and PW not in item["passwordHash"]


def test_protected_routes_require_token(cloud, call):
    for handler, route in ((resumes, "GET /resumes"), (resumes, "GET /stats"), (jobs, "GET /jobs"),
                           (upload, "POST /upload-url"), (chatbot, "POST /chat")):
        assert call(handler, route)[0] == 401, route
    assert call(resumes, "GET /resumes", token="garbage")[0] == 401
    assert call(auth, "GET /nope")[0] == 404


def test_upload_validation_and_presigned_post_policy(cloud, call):
    token = signup(call)
    assert call(upload, "POST /upload-url", token=token, body={"filename": "virus.exe"})[0] == 400
    assert call(upload, "POST /upload-url", token=token,
                body={"filename": "resume.pdf", "contentType": "text/plain"})[0] == 400
    assert call(upload, "POST /upload-url", token=token,
                body={"filename": "resume.pdf", "fileSize": "not-a-number"})[0] == 400
    assert call(upload, "POST /upload-url", token=token,
                body={"filename": "resume.pdf", "fileSize": 6 * 1024 * 1024})[0] == 400
    status, body = call(upload, "POST /upload-url", token=token, body={"filename": "../../My CV.pdf"})
    assert status == 201
    fields = body["upload"]["fields"]
    assert fields["key"].startswith("uploads/") and "/../" not in fields["key"] and " " not in fields["key"]
    assert fields["Content-Type"] == "application/pdf"
    assert "resume-test-bucket" in body["upload"]["url"]
    assert body["maxBytes"] == 5 * 1024 * 1024


def test_full_resume_pipeline(cloud, call):
    token = signup(call)
    ids = {}
    for name, data in (("priya.pdf", make_pdf(RESUMES["priya_sharma"])), ("rahul.docx", make_docx(RESUMES["rahul_verma"])),
                       ("meera.docx", make_docx(RESUMES["meera_reddy"]))):
        ids[name], _ = upload_resume(call, token, name, data)

    status, body = call(resumes, "GET /resumes", token=token)
    assert status == 200 and body["count"] == 3
    assert all(r["status"] == "PROCESSED" for r in body["resumes"])
    assert "rawText" not in str(body) and "s3Key" not in str(body)

    status, detail = call(resumes, "GET /resumes/{id}", token=token, params={"id": ids["priya.pdf"]})
    assert detail["name"] == "Priya Sharma" and "AWS" in detail["skills"] and detail["textPreview"]

    status, job = call(jobs, "POST /jobs", token=token, body={
        "title": "Backend Engineer", "requiredSkills": "python, aws, lambda, dynamodb", "minExperience": 3,
        "description": "Build serverless APIs on AWS Lambda with Python and DynamoDB"})
    assert status == 201 and job["requiredSkills"] == ["Python", "AWS", "Lambda", "DynamoDB"]

    status, ranked = call(resumes, "GET /rank", token=token, qs={"jobId": job["jobId"]})
    names = [c["name"] for c in ranked["candidates"]]
    assert names[0] == "Priya Sharma" and names[-1] == "Rahul Verma"
    assert ranked["candidates"][0]["rank"] == 1 and ranked["candidates"][0]["missing"] == []

    _, filtered = call(resumes, "GET /rank", token=token, qs={"jobId": job["jobId"], "skills": "docker", "minScore": "10"})
    assert [c["name"] for c in filtered["candidates"]] == ["Priya Sharma", "Meera Reddy"]
    assert call(resumes, "GET /rank", token=token, qs={"minScore": "abc"})[0] == 400

    _, reply = call(chatbot, "POST /chat", token=token, body={"message": "Who knows React?"})
    assert {c["name"] for c in reply["candidates"]} == {"Rahul Verma", "Meera Reddy"}
    assert call(chatbot, "POST /chat", token=token, body={"message": ""})[0] == 400

    _, stats = call(resumes, "GET /stats", token=token)
    assert stats["total"] == 3 and stats["processed"] == 3 and stats["topSkills"][0]["count"] >= 2
    assert len(stats["uploadsByDay"]) == 14 and sum(d["count"] for d in stats["uploadsByDay"]) == 3

    _, dl = call(resumes, "GET /resumes/{id}/download", token=token, params={"id": ids["rahul.docx"]})
    assert dl["url"].startswith("https://") and "X-Amz-Signature" in dl["url"]

    assert call(resumes, "DELETE /resumes/{id}", token=token, params={"id": ids["rahul.docx"]})[0] == 200
    assert call(resumes, "GET /resumes/{id}", token=token, params={"id": ids["rahul.docx"]})[0] == 404
    assert call(resumes, "GET /resumes", token=token)[1]["count"] == 2


def test_shortlist_search_and_education_filters(cloud, call):
    token = signup(call)
    rid, _ = upload_resume(call, token, "priya.pdf", make_pdf(RESUMES["priya_sharma"]))

    status, body = call(resumes, "PUT /resumes/{id}/shortlist", token=token,
                        params={"id": rid}, body={"shortlisted": True})
    assert status == 200 and body["shortlisted"] is True
    _, stats = call(resumes, "GET /stats", token=token)
    assert stats["candidateCount"] == 1 and stats["shortlisted"] == 1
    assert call(resumes, "PUT /resumes/{id}/shortlist", token=token,
                params={"id": rid}, body={"shortlisted": "yes"})[0] == 400
    _, filtered = call(resumes, "GET /rank", token=token,
                       qs={"education": "master", "search": "Priya"})
    assert filtered["count"] == 1


def test_failed_parse_is_recorded(cloud, call):
    token = signup(call)
    rid, _ = upload_resume(call, token, "scan.pdf", b"%PDF-1.4 this is not really a pdf")
    _, detail = call(resumes, "GET /resumes/{id}", token=token, params={"id": rid})
    assert detail["status"] == "FAILED" and "PDF" in detail["errorMessage"]
    _, stats = call(resumes, "GET /stats", token=token)
    assert stats["failed"] == 1 and stats["processed"] == 0


def test_users_cannot_see_each_others_data(cloud, call):
    alice, bob = signup(call, "alice@example.com", "Alice A"), signup(call, "bob@example.com", "Bob B")
    rid, _ = upload_resume(call, alice, "priya.docx", make_docx(RESUMES["priya_sharma"]))
    assert call(resumes, "GET /resumes", token=bob)[1]["count"] == 0
    assert call(resumes, "GET /resumes/{id}", token=bob, params={"id": rid})[0] == 404
    assert call(resumes, "DELETE /resumes/{id}", token=bob, params={"id": rid})[0] == 404
    assert call(resumes, "GET /resumes/{id}/download", token=bob, params={"id": rid})[0] == 404
    _, job = call(jobs, "POST /jobs", token=alice, body={"title": "Dev", "requiredSkills": ["Python"]})
    assert call(jobs, "GET /jobs", token=bob)[1]["jobs"] == []
    assert call(resumes, "GET /rank", token=bob, qs={"jobId": job["jobId"]})[0] == 404


def test_orphan_upload_creates_no_record(cloud, call):
    key = "uploads/ghost/abc123/cv.txt"
    boto3.client("s3", region_name="ap-south-1").put_object(Bucket="resume-test-bucket", Key=key, Body=RESUMES["priya_sharma"].encode())
    parser.lambda_handler({"Records": [{"s3": {"bucket": {"name": "resume-test-bucket"}, "object": {"key": key}}}]}, None)
    items = boto3.resource("dynamodb", region_name="ap-south-1").Table("resumes").scan()["Items"]
    assert items == []


def test_duplicate_s3_event_does_not_reprocess(cloud, call):
    token = signup(call)
    rid, upload_body = upload_resume(call, token, "priya.pdf", make_pdf(RESUMES["priya_sharma"]))
    key = upload_body["upload"]["fields"]["key"]
    parser.lambda_handler({"Records": [{"s3": {"bucket": {"name": "resume-test-bucket"}, "object": {"key": key}}}]}, None)
    _, detail = call(resumes, "GET /resumes/{id}", token=token, params={"id": rid})
    assert detail["status"] == "PROCESSED"


def test_job_validation_and_auto_skill_extraction(cloud, call):
    token = signup(call)
    assert call(jobs, "POST /jobs", token=token, body={"title": "x"})[0] == 400
    assert call(jobs, "POST /jobs", token=token, body={"title": "Dev", "minExperience": 99})[0] == 400
    status, job = call(jobs, "POST /jobs", token=token, body={"title": "Data Analyst", "description": "Need SQL, Tableau and Python."})
    assert status == 201 and set(job["requiredSkills"]) == {"Python", "SQL", "Tableau"}
    assert call(jobs, "DELETE /jobs/{id}", token=token, params={"id": job["jobId"]})[0] == 200
    assert call(jobs, "GET /jobs", token=token)[1]["jobs"] == []


def test_malformed_json_returns_400_not_500(cloud, call):
    res = auth.lambda_handler({"routeKey": "POST /auth/login", "headers": {}, "body": "{oops"}, None)
    assert res["statusCode"] == 400


def test_security_headers_and_resume_pagination(cloud, call):
    token = signup(call)
    for name in ("one.pdf", "two.pdf", "three.pdf"):
        upload_resume(call, token, name, make_pdf(RESUMES["priya_sharma"]))
    res = resumes.lambda_handler(make_event("GET /resumes", token=token, qs={"limit": "2", "offset": "1"}), None)
    body = __import__("json").loads(res["body"])
    assert res["statusCode"] == 200
    assert body["count"] == 2 and body["total"] == 3 and body["hasMore"] is False
    assert res["headers"]["X-Content-Type-Options"] == "nosniff"
    assert res["headers"]["X-Frame-Options"] == "DENY"
    assert call(resumes, "GET /resumes", token=token, qs={"limit": "0"})[0] == 400
