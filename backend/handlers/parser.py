"""S3 ObjectCreated trigger: parse the resume, analyse it and store the result in DynamoDB."""
import logging
from datetime import datetime, timezone
from urllib.parse import unquote_plus

from botocore.exceptions import ClientError

from common.analysis import analyze
from common.aws import s3, table, update_attrs
from common.parsing import ParseError, extract_text

logger = logging.getLogger()
logger.setLevel("INFO")


def process_object(bucket_name, key):
    parts = key.split("/")
    if len(parts) < 4 or parts[0] != "uploads":
        logger.warning("Ignoring unexpected key %s", key)
        return
    user_id, resume_id, filename = parts[1], parts[2], parts[-1]
    tbl = table("RESUMES_TABLE")
    item_key = {"userId": user_id, "resumeId": resume_id}
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        existing = tbl.get_item(Key=item_key).get("Item")
        if not existing:
            logger.warning("Ignoring orphan upload key=%s", key)
            return
        if existing.get("status") == "PROCESSED":
            logger.info("Ignoring duplicate S3 event resume=%s", resume_id)
            return
        update_attrs(tbl, item_key, {"status": "PROCESSING"}, remove=["errorMessage"])
        data = s3().get_object(Bucket=bucket_name, Key=key)["Body"].read()
        if len(data) > 5 * 1024 * 1024:
            raise ParseError("The resume exceeds the 5 MB upload limit")
        text = extract_text(data, filename)
        result = analyze(text)
        result.update({"status": "PROCESSED", "rawText": text, "processedAt": now})
        update_attrs(tbl, item_key, result, remove=["errorMessage"], condition="attribute_exists(resumeId)")
        logger.info("Processed resume=%s skills=%d score=%s", resume_id, len(result["skills"]), result["score"])
    except ParseError as exc:
        logger.warning("Parse failed resume=%s: %s", resume_id, exc)
        _mark_failed(tbl, item_key, str(exc), now)
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            logger.warning("No DynamoDB record for key %s (orphan upload)", key)
            return
        logger.error("ERROR AWS failure resume=%s: %s", resume_id, exc)
        _mark_failed(tbl, item_key, "Temporary processing error. Please re-upload.", now)
    except Exception:  # noqa: BLE001
        logger.exception("ERROR unexpected failure resume=%s", resume_id)
        _mark_failed(tbl, item_key, "Unexpected error while analysing this resume.", now)


def _mark_failed(tbl, item_key, message, now):
    try:
        update_attrs(tbl, item_key, {"status": "FAILED", "errorMessage": message, "processedAt": now},
                     condition="attribute_exists(resumeId)")
    except ClientError:
        pass


def lambda_handler(event, context):
    for record in event.get("Records", []):
        process_object(record["s3"]["bucket"]["name"], unquote_plus(record["s3"]["object"]["key"]))
