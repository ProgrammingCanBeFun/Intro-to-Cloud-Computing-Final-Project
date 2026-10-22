import json
import logging
import os
from datetime import datetime, timezone
from io import BytesIO
from urllib.parse import quote, unquote_plus

import boto3
from PIL import Image

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")
ses = boto3.client("ses")
TABLE_NAME = os.environ["JOBS_TABLE"]
UPLOAD_BUCKET = os.environ["UPLOAD_BUCKET"]
OUTPUT_BUCKET = os.environ["OUTPUT_BUCKET"]
SENDER_EMAIL = os.environ["SENDER_EMAIL"]
MAX_PIXELS = 20_000_000
PALETTES = {
    "classic": [
        "#140c1c", "#442434", "#30346d", "#4e4a4e",
        "#854c30", "#346856", "#d04648", "#757161",
        "#597dce", "#d27d2c", "#8595a1", "#6daa2c",
        "#d2aa99", "#6dc2ca", "#dad45e", "#deeed6",
    ],
    "grayscale": ["#191919", "#595959", "#999999", "#eeeeee"],
    "gameboy": ["#0f380f", "#306230", "#8bac0f", "#9bbc0f"],
}


def palette_image(colors):
    image = Image.new("P", (1, 1))
    values = []
    for color in colors:
        values.extend(bytes.fromhex(color.removeprefix("#")))
    values.extend([0] * (768 - len(values)))
    image.putpalette(values)
    return image


def pixel_art(image_bytes, pixel_size, palette_name):
    with Image.open(BytesIO(image_bytes)) as source:
        if source.width * source.height > MAX_PIXELS:
            raise ValueError("Image exceeds the maximum pixel count.")
        source.load()
        rgba = source.convert("RGBA")
    width, height = rgba.size
    small_size = (max(1, width // pixel_size), max(1, height // pixel_size))
    reduced = rgba.resize(small_size, Image.Resampling.BOX)
    alpha = reduced.getchannel("A")
    quantized = reduced.convert("RGB").quantize(
        palette=palette_image(PALETTES[palette_name]),
        dither=Image.Dither.NONE,
    )
    colored = quantized.convert("RGB").convert("RGBA")
    colored.putalpha(alpha)
    return colored.resize((width, height), Image.Resampling.NEAREST)


def handle_record(record):
    bucket = record["s3"]["bucket"]["name"]
    key = unquote_plus(record["s3"]["object"]["key"])
    if bucket != UPLOAD_BUCKET or not key.startswith("uploads/"):
        logger.warning("Ignoring unexpected S3 event for %s/%s", bucket, key)
        return

    parts = key.split("/")
    if len(parts) != 3 or not parts[1]:
        logger.warning("Ignoring malformed upload key: %s", key)
        return
    job_id = parts[1]
    table = dynamodb.Table(TABLE_NAME)
    result = table.get_item(Key={"job_id": job_id}, ConsistentRead=True)
    job = result.get("Item")
    if not job or job.get("source_key") != key:
        logger.warning("Ignoring upload without a matching job: %s", key)
        return
    if job.get("status") == "complete":
        logger.info("Job %s has already completed", job_id)
        return

    try:
        table.update_item(
            Key={"job_id": job_id},
            UpdateExpression="SET #status = :status",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={":status": "processing"},
        )
        source_object = s3.get_object(Bucket=bucket, Key=key)
        if source_object["ContentLength"] > 10 * 1024 * 1024:
            raise ValueError("Image exceeds the 10 MiB upload limit.")
        source = source_object["Body"].read()
        output = pixel_art(source, int(job["pixel_size"]), job["palette"])
        output_key = f"results/{job_id}/pixel-art.png"
        buffer = BytesIO()
        output.save(buffer, format="PNG", optimize=True)
        s3.put_object(
            Bucket=OUTPUT_BUCKET,
            Key=output_key,
            Body=buffer.getvalue(),
            ContentType="image/png",
            ServerSideEncryption="AES256",
        )
        download_url = (
            f"{os.environ['API_BASE_URL']}/download"
            f"?job_id={quote(job_id)}&token={quote(job['download_token'])}"
        )
        table.update_item(
            Key={"job_id": job_id},
            UpdateExpression=(
                "SET #status = :status, output_key = :output_key, "
                "completed_at = :completed_at"
            ),
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={
                ":status": "complete",
                ":output_key": output_key,
                ":completed_at": datetime.now(timezone.utc).isoformat(),
            },
        )
        ses.send_email(
            Source=SENDER_EMAIL,
            Destination={"ToAddresses": [job["email"]]},
            Message={
                "Subject": {"Data": "Your pixel art is ready!"},
                "Body": {
                    "Text": {
                        "Data": (
                            "Your pixel art is ready to download:\n\n"
                            f"{download_url}\n\n"
                            "This private link creates a fresh, short-lived download "
                            "when opened. The image is kept for 30 days."
                        )
                    }
                },
            },
        )
        logger.info("Processed pixel-art job %s", job_id)
    except Exception as error:
        logger.exception("Failed to process pixel-art job %s", job_id)
        try:
            table.update_item(
                Key={"job_id": job_id},
                UpdateExpression="SET #status = :status, error_message = :error",
                ExpressionAttributeNames={"#status": "status"},
                ExpressionAttributeValues={
                    ":status": "failed",
                    ":error": str(error)[:500],
                },
            )
        except Exception:
            logger.exception("Could not mark job %s as failed", job_id)
        raise


def lambda_handler(event, context):
    failures = []
    for record in event.get("Records", []):
        try:
            handle_record(record)
        except Exception as error:
            failures.append({"itemIdentifier": record.get("s3", {}).get("object", {}).get("key", "unknown")})
            logger.error("Record processing failed: %s", error)
    if failures:
        raise RuntimeError(f"Failed to process {len(failures)} S3 record(s).")
    return {"statusCode": 200, "body": json.dumps({"message": "Processed uploads."})}
