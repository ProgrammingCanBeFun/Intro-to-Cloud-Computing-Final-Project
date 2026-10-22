variable "aws_region" {
  description = "AWS region for the application resources."
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Lowercase project name used in resource names."
  type        = string
  default     = "pixel-art"
}

variable "sender_email" {
  description = "SES-verified email address used to send result links."
  type        = string
}

variable "frontend_origin" {
  description = "Allowed browser origin for API and upload requests."
  type        = string
  default     = "http://localhost:5173"
}

variable "log_retention_days" {
  description = "CloudWatch log retention period."
  type        = number
  default     = 30
}
