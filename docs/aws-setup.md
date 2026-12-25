# AWS Setup

This document describes how the AWS environment for the project is set up.

## 1. Account and region

- **Region:** ap-southeast-2 (Asia Pacific, Sydney) for every resource
- **Account:** an AWS account provided for the certification project, governed by an organisation policy (service control policy) that restricts some services and regions
- **Console access:** used for Amplify hosting, CloudWatch, IAM review and DynamoDB inspection
- **Command-line access:** a dedicated IAM user for deployments (`resume-ai-deployer`) with an access key

## 2. Command-line tools

| Tool | Setup |
|---|---|
| AWS CLI v2 | `aws configure` with the deployer's access key, region `ap-southeast-2`, output `json` |
| AWS SAM CLI | Installed separately; uses the same credentials |
| Check | `aws sts get-caller-identity` prints the account without an error |

Good practice followed: the access key is never committed or pasted into chats or documents; it is rotated when there is any doubt, by creating a second key, switching the CLI to it, then deactivating and deleting the old one.

## 3. Services and resources

| Service | Resource created | Purpose |
|---|---|---|
| CloudFormation (through SAM) | Stack `resume-ai` | Creates and updates everything below |
| API Gateway (HTTP API) | One API with routes for auth, upload URL, resumes, jobs, ranking and chat | Public entry point with throttling and CORS |
| Lambda (Python 3.11) | auth, upload, parser, resumes, jobs and chat functions | Business logic; memory 1024 MB for all functions, timeout 15 s (parser: 60 s) |
| S3 | Private resume bucket (`uploads/` prefix) | Stores uploaded resumes; block public access, encryption, TLS-only policy |
| S3 | Frontend bucket (created by the template) | Part of the template's optional CloudFront setup, not used for hosting |
| DynamoDB | Users, Resumes and Jobs tables (on-demand) | Accounts, analysis results and jobs |
| IAM | One role with an inline policy per Lambda function | Least-privilege access |
| CloudWatch | Log group (14-day retention), metric filter, alarms, dashboard `resume-ai-overview` | Monitoring |
| Amplify Hosting | App `resume-ai` (zip deployment) | Serves the React frontend over HTTPS |

## 4. Permissions

Each Lambda function has its own policy that allows only what it needs, for example the parser can read objects under `uploads/*` in the resume bucket and read and update items in the Resumes table. No function has administrator access. See the permissions table in `docs/ARCHITECTURE.md`.

## 5. Restrictions in this account

- CloudFront is not used; the template keeps it optional
- The deployment user cannot list or manage Amplify apps through the command line, and some regions are denied by the organisation policy, so Amplify is managed through the console
- Frontend routing therefore uses hash URLs instead of server rewrite rules

## 6. Monitoring and cost

- The `resume-ai-overview` dashboard shows API requests, 4xx and 5xx errors, p50 and p95 latency, parser invocations, errors and duration, and application errors
- Alarms fire on parser errors and on repeated application errors
- All services are pay-per-use, so cost is low for a student project; an AWS Budget alert is recommended as a safeguard

## 7. Checklist for a new environment

1. Create or obtain an AWS account and choose region ap-southeast-2
2. Create an IAM user for deployments and an access key; run `aws configure`
3. Install the AWS CLI, SAM CLI, Python 3.11 and Node.js
4. Follow `docs/deployment-guide.md`
