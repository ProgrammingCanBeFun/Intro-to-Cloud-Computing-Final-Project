# Pixel Art Studio

Turn an image into pixel art and receive a private download link by email. The
application uses a React frontend, API Gateway, Lambda, private S3 buckets,
DynamoDB, SES, and CloudFront. Terraform manages all AWS infrastructure.

## Requirements

- Node.js 20 or newer and npm
- Python 3 and pip (the processor package is built for Lambda's Python 3.12 runtime)
- Terraform 1.6 or newer
- AWS CLI and an AWS account configured with credentials
- An SES-verified sender email address; in SES sandbox mode, recipient addresses
  must also be verified

## Run the frontend locally

```powershell
cd frontend
npm install
Copy-Item ..\.env.example .env.local
npm run dev
```

Set `VITE_API_BASE_URL` in `frontend/.env.local` to the API Gateway URL printed
by Terraform. Until the API is deployed, the form will explain that it is not
configured.

## Build and deploy

1. From the project root, build the processor package and copy the example
   Terraform settings:

   ```powershell
   py -m pip install --platform manylinux2014_x86_64 --implementation cp --python-version 3.12 --only-binary=:all: -r lambda\processor\requirements.txt -t terraform\build\processor
   Copy-Item lambda\processor\lambda_function.py terraform\build\processor\
   Copy-Item terraform\terraform.tfvars.example terraform\terraform.tfvars
   ```

   Edit `terraform\terraform.tfvars` and set `sender_email` to an address you
   control. Add any recipient addresses that need verification while SES is in
   the sandbox to `ses_recipient_emails`. Terraform creates SES identities and
   sends verification emails; confirm each identity in its inbox before trying
   to generate an image.

   ```powershell
   cd terraform
   terraform init
   terraform apply
   ```

2. Set `frontend_origin` to your deployed CloudFront
   URL after the first apply, then apply again to restrict API CORS to that
   origin. The initial default permits local development and deployment setup.

3. Set `VITE_API_BASE_URL` in `frontend/.env.production` to Terraform's
   `api_base_url` output, then build and upload the site:

   ```powershell
   cd ..\frontend
   npm install
   npm run build
   aws s3 sync dist s3://<frontend_bucket_name> --delete
   aws cloudfront create-invalidation --distribution-id <cloudfront_distribution_id> --paths "/*"
   ```

   Replace the placeholders with `frontend_bucket_name` and
   `cloudfront_distribution_id` outputs. Visit `cloudfront_url` to use the app.

## Workflow and security

The browser requests a presigned upload URL from the upload Lambda, then uploads
the image directly to a private S3 bucket. S3 invokes the processor Lambda,
which pixelates and recolors the image, stores a PNG in a separate private
bucket, updates the DynamoDB job, and emails the requester a private download
link. Opening the link validates its unguessable token and redirects to a
15-minute presigned URL. Uploaded images, results, and job records expire after
30 days.

Only PNG and JPEG inputs up to 10 MiB are accepted. Pixel size controls the
coarseness of the output; palettes are Classic, Grayscale, and Game Boy. S3
objects are encrypted at rest, public access is blocked, API inputs are
validated, and each Lambda role is scoped to its required resources. CloudWatch
log groups are created with configurable retention.

Terraform does not upload frontend assets. The CLI sync above publishes the
build to the private CloudFront origin bucket; Terraform still owns the bucket,
distribution, policies, and every other AWS resource.

## Tear down

After you no longer need the deployed resources, empty the frontend and image
buckets, then run `terraform destroy` from `terraform/`. The buckets intentionally
prevent Terraform from deleting user data automatically.
