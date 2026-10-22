import hmac
import json
import logging
import os
import re
import secrets
import uuid
from datetime import datetime, timezone

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

AWS_REGION = os.environ["AWS_REGION"]
s3 = boto3.client(
    "s3",
    region_name=AWS_REGION,
    endpoint_url=f"https://s3.{AWS_REGION}.amazonaws.com",
)
dynamodb = boto3.resource("dynamodb")
TABLE_NAME = os.environ["JOBS_TABLE"]
UPLOAD_BUCKET = os.environ["UPLOAD_BUCKET"]
OUTPUT_BUCKET = os.environ["OUTPUT_BUCKET"]
MAX_FILE_SIZE = 10 * 1024 * 1024
DOWNLOAD_EXPIRY = 15 * 60
ALLOWED_TYPES = {"image/png": ".png", "image/jpeg": ".jpg"}
ALLOWED_PIXEL_SIZES = {8, 12, 20, 32}
ALLOWED_PALETTES = {"classic", "grayscale", "gameboy"}
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def create_download(event):
    query = event.get("queryStringParameters") or {}
    job_id = query.get("job_id", "")
    token = query.get("token", "")
    if not job_id or not token:
        return response(400, {"error": "Download link is incomplete."})

    try:
        job = dynamodb.Table(TABLE_NAME).get_item(
            Key={"job_id": job_id},
            ConsistentRead=True,
        ).get("Item")
        if (
            not job
            or not hmac.compare_digest(job.get("download_token", ""), token)
            or job.get("status") != "complete"
            or not job.get("output_key")
        ):
            return response(404, {"error": "This download link is invalid or expired."})
        download_url = s3.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": OUTPUT_BUCKET,
                "Key": job["output_key"],
                "ResponseContentDisposition": 'attachment; filename="pixel-art.png"',
            },
            ExpiresIn=DOWNLOAD_EXPIRY,
        )
    except Exception:
        logger.exception("Could not create a download link")
        return response(500, {"error": "Could not prepare the download. Please try again."})

    return {
        "statusCode": 302,
        "headers": {
            "Location": download_url,
            "Cache-Control": "no-store",
        },
        "body": "",
    }


def lambda_handler(event, context):
    if event.get("requestContext", {}).get("http", {}).get("method") == "GET":
        return create_download(event)

    try:
        payload = json.loads(event.get("body") or "{}")
    except (TypeError, json.JSONDecodeError):
        return response(400, {"error": "Request body must be valid JSON."})
    if not isinstance(payload, dict):
        return response(400, {"error": "Request body must be a JSON object."})

    email = payload.get("email", "")
    content_type = payload.get("content_type", "")
    pixel_size = payload.get("pixel_size")

    if not isinstance(email, str) or not EMAIL_PATTERN.fullmatch(email):
        return response(400, {"error": "Enter a valid email address."})
    if not isinstance(content_type, str) or content_type not in ALLOWED_TYPES:
        return response(400, {"error": "Only PNG and JPEG images are supported."})
    if (
        isinstance(pixel_size, bool)
        or not isinstance(pixel_size, int)
        or pixel_size not in ALLOWED_PIXEL_SIZES
    ):
        return response(400, {"error": "Choose a supported pixel size."})
    palette = payload.get("palette")
    if not isinstance(palette, str) or palette not in ALLOWED_PALETTES:
        return response(400, {"error": "Choose a supported color palette."})
    file_size = payload.get("file_size")
    if (
        isinstance(file_size, bool)
        or not isinstance(file_size, int)
        or file_size < 1
        or file_size > MAX_FILE_SIZE
    ):
        return response(400, {"error": "Image must be between 1 byte and 10 MiB."})

    job_id = str(uuid.uuid4())
    download_token = secrets.token_urlsafe(32)
    object_key = f"uploads/{job_id}/source{ALLOWED_TYPES[content_type]}"
    table = dynamodb.Table(TABLE_NAME)
    try:
        upload = s3.generate_presigned_post(
            Bucket=UPLOAD_BUCKET,
            Key=object_key,
            Fields={"Content-Type": content_type},
            Conditions=[
                {"Content-Type": content_type},
                ["content-length-range", 1, MAX_FILE_SIZE],
            ],
            ExpiresIn=900,
        )
        table.put_item(
            Item={
                "job_id": job_id,
                "email": email,
                "download_token": download_token,
                "palette": palette,
                "pixel_size": pixel_size,
                "source_key": object_key,
                "status": "uploading",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "expires_at": int(datetime.now(timezone.utc).timestamp()) + 30 * 86400,
            },
            ConditionExpression="attribute_not_exists(job_id)",
        )
    except Exception:
        logger.exception("Could not create upload job")
        return response(500, {"error": "Could not start your upload. Please try again."})

    return response(
        200,
        {
            "job_id": job_id,
            "upload_url": upload["url"],
            "upload_fields": upload["fields"],
            "object_key": object_key,
        },
    )
