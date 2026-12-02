# CloudVault | AWS Serverless Document Management

AI-assisted portfolio prototype of an authenticated serverless upload and retrieval API. It includes an AWS SAM infrastructure template and Python Lambda backend. Local unit tests use mocked AWS clients; the infrastructure has not been deployed or integration-tested on AWS.

## Architecture
```mermaid
flowchart LR
 U[Authenticated client] --> C[Cognito user pool]
 U --> A[API Gateway]
 C --> A
 A --> L[Lambda]
 L --> D[DynamoDB metadata]
 L --> S[S3 presigned URLs]
 U --> S
 L --> W[CloudWatch Logs]
```

## Local validation
Requires Python 3.12 (tests use the standard library).
```sh
python -m unittest discover -s tests -v
```
See TEST_RESULTS.txt for the local run.

## Deploy to an authorized AWS sandbox
Install AWS CLI v2 and AWS SAM CLI. Configure an approved AWS profile with short-lived credentials and deployment permissions. Review the template, costs and policies before deployment. Resources can incur charges even with low usage.
```sh
sam validate --lint
sam build
sam deploy --guided
```
Choose a stack name such as cloudvault-demo and region ap-south-1. Allow SAM to create IAM roles. Record stack outputs ApiUrl, UserPoolId, ClientId and BucketName.

Create a test user using the Cognito console and complete its temporary-password challenge. Obtain a Cognito ID token using the app client and an approved client or SDK; do not publish the token. Send requests with Authorization set to the ID token (Cognito REST API authorizer). Use a second test user to verify that another user's document ID returns 404.

## API
- POST /documents, JSON body `{"name":"report.pdf"}`: returns document ID and an S3 presigned POST. Submit the returned fields with a multipart file upload to the returned URL. The policy limits the upload to 1–5 MiB and expires after five minutes.
- GET /documents/{id}: returns metadata and a short-lived download URL for the authenticated owner. Upload the file before requesting the download.

## Security design
Cognito authorizer verifies tokens at API Gateway. Lambda uses the authenticated subject, not a caller-supplied owner. DynamoDB uses owner and document ID as its composite key. S3 blocks public access, encrypts objects at rest, denies insecure transport and uses short-lived signed requests. IAM grants Lambda only the listed object and table operations. Logs do not intentionally include credentials or URLs.

## Limitations
The API creates metadata before upload; failed uploads can leave stale metadata. The upload policy is reusable until expiration. Files expire after seven days but metadata does not automatically expire. No malware scanning, document listing, version management or production load testing is provided. Presigned URLs are bearer credentials; never share them publicly. Mock tests do not verify deployed Cognito or IAM behavior.

## Cleanup
In the sandbox, empty the S3 bucket using the AWS console (only this project's bucket), then run `sam delete --stack-name cloudvault-demo` with the correct region/profile. Confirm all resources are deleted. Check billing afterward.

## Personal contribution
Run the tests, deploy to your own authorized sandbox, exercise both users and record actual results before claiming hands-on AWS experience.
