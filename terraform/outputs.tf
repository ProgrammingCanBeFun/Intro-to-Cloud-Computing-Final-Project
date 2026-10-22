output "api_base_url" {
  description = "Base URL for the HTTP API; set this as VITE_API_BASE_URL."
  value       = aws_apigatewayv2_api.http.api_endpoint
}

output "frontend_bucket_name" {
  description = "Private S3 bucket used to host the built frontend."
  value       = aws_s3_bucket.frontend.bucket
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID for frontend cache invalidations."
  value       = aws_cloudfront_distribution.frontend.id
}

output "cloudfront_url" {
  description = "Public HTTPS URL of the frontend."
  value       = "https://${aws_cloudfront_distribution.frontend.domain_name}"
}

output "uploads_bucket_name" {
  description = "Private S3 bucket for incoming images."
  value       = aws_s3_bucket.uploads.bucket
}
