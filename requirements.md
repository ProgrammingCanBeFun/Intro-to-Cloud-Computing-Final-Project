- Attachments

## Logging

- CloudWatch Log Groups

---

# Project Structure

```text
project/
|
├── terraform/
│   ├── main.tf
│   ├── variables.tf
│   ├── outputs.tf
│   ├── s3.tf
│   ├── iam.tf
│   ├── dynamodb.tf
│   ├── ses.tf
│   ├── lambda.tf
│   ├── cloudfront.tf
│   └── api_gateway.tf
|
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── vite.config.js
|
├── lambda/
│   ├── upload/
│   │   ├── lambda_function.py
│   │   └── requirements.txt
│   |
│   └── processor/
│       ├── lambda_function.py
│       └── requirements.txt
|
└── README.md
```

---

# Non-Functional Requirements

- Use serverless architecture.
- Use Terraform for all infrastructure.
- Use React functional components and hooks.
- Use Material UI components throughout.
- Use environment variables for configuration.
- No hardcoded AWS resource ARNs.
- Follow AWS least-privilege IAM principles.
- Include comments and documentation.

---

# Acceptance Criteria

A user can:

1. Open the application.
2. Provide an email address.
3. Upload an image.
4. Select pixel size.
5. Select palette.
6. Click Generate.
7. Successfully upload image.
8. Have image converted by Lambda.
9. Receive SES email.
10. Download generated pixel art image from provided link.

All AWS infrastructure must be managed through Terraform.