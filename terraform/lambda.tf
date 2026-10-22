data "archive_file" "upload" {
  type        = "zip"
  source_dir  = "${path.module}/../lambda/upload"
  output_path = "${path.module}/build/upload.zip"
}

data "archive_file" "processor" {
  type        = "zip"
  source_dir  = "${path.module}/build/processor"
  output_path = "${path.module}/build/processor.zip"
}

resource "aws_lambda_function" "upload" {
  function_name    = "${local.name_prefix}-upload"
  role             = aws_iam_role.upload.arn
  runtime          = "python3.12"
  handler          = "lambda_function.lambda_handler"
  filename         = data.archive_file.upload.output_path
  source_code_hash = data.archive_file.upload.output_base64sha256
  timeout          = 15
  memory_size      = 128

  environment {
    variables = {
      JOBS_TABLE    = aws_dynamodb_table.jobs.name
      UPLOAD_BUCKET = aws_s3_bucket.uploads.bucket
      OUTPUT_BUCKET = aws_s3_bucket.results.bucket
    }
  }

  depends_on = [aws_cloudwatch_log_group.upload]
}

resource "aws_lambda_function" "processor" {
  function_name    = "${local.name_prefix}-processor"
  role             = aws_iam_role.processor.arn
  runtime          = "python3.12"
  handler          = "lambda_function.lambda_handler"
  filename         = data.archive_file.processor.output_path
  source_code_hash = data.archive_file.processor.output_base64sha256
  timeout          = 60
  memory_size      = 1024
  architectures    = ["x86_64"]

  environment {
    variables = {
      JOBS_TABLE    = aws_dynamodb_table.jobs.name
      UPLOAD_BUCKET = aws_s3_bucket.uploads.bucket
      OUTPUT_BUCKET = aws_s3_bucket.results.bucket
      SENDER_EMAIL  = var.sender_email
      API_BASE_URL  = aws_apigatewayv2_api.http.api_endpoint
    }
  }

  depends_on = [aws_cloudwatch_log_group.processor]
}

resource "aws_lambda_permission" "allow_upload_bucket" {
  statement_id  = "AllowS3Invoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.processor.function_name
  principal     = "s3.amazonaws.com"
  source_arn    = aws_s3_bucket.uploads.arn
}
