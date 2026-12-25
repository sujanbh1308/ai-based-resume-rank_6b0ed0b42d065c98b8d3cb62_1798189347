# Project Audit

## 1. Audit scope

The initial audit inspected the workspace, nearby project directories, the primary
`resume-ai` implementation, and the secondary starter implementation. No source
files were changed during discovery.

## 2. Existing project structure

### Primary baseline: `C:\Users\dell\Downloads\skill\resume-ai`

The primary implementation contains:

- React/Vite/Tailwind frontend
- Python Lambda handlers for authentication, upload, parsing, jobs, ranking,
  history, dashboard statistics, download/delete, and chat
- AWS SAM infrastructure template
- DynamoDB, S3, API Gateway, CloudFront, IAM, CloudWatch, and X-Ray resources
- Unit and integration tests using Moto
- PDF, DOCX, and TXT parsing samples
- Deployment scripts for Linux/macOS and Windows
- Existing requirements and architecture documentation

### Secondary baseline: `C:\Users\dell\Downloads\skill wallet project\AI-Resume-Ranking-Platform`

The secondary directory is an earlier AWS SAM starter. It contains separate
React, Lambda, SAM, documentation, and scoring-test files, but it is less
complete than `resume-ai` and has no Git repository metadata.

## 3. Completed functionality

The primary baseline already includes:

- bcrypt password hashing
- JWT registration, login, and protected handlers
- 8-hour signed JWTs
- PDF, DOCX, and TXT extraction
- S3 pre-signed POST uploads
- PENDING/PROCESSED/FAILED processing state
- DynamoDB resume, job, and user records
- Skill taxonomy and deterministic profile/job scoring
- Candidate ranking and filtering
- Candidate detail and download/delete operations
- Recruiter chatbot retrieval logic
- Dashboard statistics calculated from stored records
- User ownership checks on candidate, job, chat, and download operations
- SAM resources for API Gateway, Lambda, S3, DynamoDB, CloudFront, IAM,
  CloudWatch, and API throttling

## 4. Missing or incomplete functionality

- No Git repository or remote is configured in the inspected projects.
- The requested workspace `C:\Users\dell\Downloads\sskill` is empty.
- There is no `AGENTS.md`, top-level environment template, or one-command local
  bootstrap script.
- The primary project has no actual AI-provider integration. The deterministic
  scoring implementation is the only configured analysis fallback.
- The frontend is missing automated test tooling and tests.
- No refresh-token, logout/revocation, MFA, or identity-provider integration is
  present.
- No malware scan or malware-scan status is implemented.
- No OCR path is implemented for image-only or scanned PDFs.
- Chatbot is rule-based and only has limited retrieval intents.
- Upload supports TXT locally even though PDF/DOCX are the project requirements.
- No explicit shortlist persisted field or shortlist API is present.
- No candidates comparison endpoint is present; comparison is implemented in
  frontend/chat logic rather than as a dedicated API contract.
- No pagination is implemented for candidate history or ranking.
- No WAF, Cognito, Secrets Manager, KMS key policy, audit trail, or retention
  lifecycle policy is implemented.
- The secondary project has broad starter limitations: wildcard CORS, broad
  DynamoDB CRUD policies in places, weak candidate isolation, incomplete
  schemas, and no complete dashboard/chat implementation.

## 5. Errors and security findings

1. **AWS credentials are stored in plaintext in `~/.aws/credentials`.** This
   file must be considered exposed. Rotate the access key and remove local
   credentials after configuring an approved temporary role or credential
   process.
2. **The AWS region is configured as `ap-southeast-2`, while the primary SAM
   configuration and deploy script default to `ap-south-1`.** Deployment should
   use one explicitly configured region.
3. **AWS CLI calls were not usable during the audit** because endpoints could
   not be reached from this environment.
4. **The primary project includes `.jwt-secret` and ignores it**, but no Git
   repository exists yet. The secret file must be migrated to an environment-
   parameter or Secrets Manager workflow and never committed.
5. `frontend/.env.production` is present and currently stores no usable API URL
   (`VITE_API_URL=None`). It is ignored by Git in the intended setup.
6. PowerShell execution policy blocks `npm.ps1`; deployment should use
   `npm.cmd` or an approved script-policy setting.
7. Python test dependencies are not installed. The baseline pytest run stopped
   with `ModuleNotFoundError: moto`.
8. Frontend build succeeds locally with `npm.cmd run build`.
9. SAM template validation succeeds.
10. The primary SAM template creates no dedicated resource-level KMS keys or
    Secrets Manager secret.
11. JWT HS256 uses a single 32+ character deployment parameter. There is no
    rotation, issuer/audience validation, or revocation mechanism.
12. API Gateway access logs omit authorization tokens and bodies, which is
    appropriate, but no application audit trail is maintained.
13. Upload object keys contain UUIDs and reject unsupported extensions, but
    filename and content type alone do not prove file contents.
14. The secondary starter returns exception details to clients in its auth
    handler when `DEBUG=1`; the primary implementation avoids this pattern.

## 6. AWS resources already configured or declared

Declared by the primary SAM template:

- API Gateway HTTP API
- Lambda functions
- S3 resume and frontend buckets
- DynamoDB Users, Resumes, and Jobs tables
- CloudFront distribution and origin access control
- IAM function policies
- CloudWatch log groups, metric filter, alarms, and dashboard
- X-Ray tracing
- API throttling and access logs

No deployed CloudFormation stack was verified. AWS CLI configuration and network
availability prevented deployment/status confirmation.

## 7. GitHub and Git status

- No `.git` directory was found in either resume implementation.
- No configured remote was found.
- The `sskill` workspace is not a Git repository.
- GitHub repository URL is unknown.
- No commits or deployment status can be claimed.

## 8. Baseline test evidence

| Check | Result |
|---|---|
| Frontend production build | Passed |
| SAM template validation | Passed |
| pytest suite | Blocked: `moto` is not installed |
| AWS identity/stacks | Blocked: AWS endpoint could not be reached |
| Git/remote verification | No repository or remote exists |

## 9. Proposed architecture

React/Vite frontend
-> API Gateway HTTP API
-> JWT-protected Lambda handlers
-> DynamoDB for users, resumes, jobs, and audit data
-> S3 for original resume objects
-> S3 event trigger
-> parsing and deterministic/optional AI analysis Lambda
-> candidate rank/chat/dashboard handlers
-> CloudWatch, X-Ray, IAM, and optional WAF/Secrets Manager

## 10. Milestone plan

### Milestone 1 - Requirements Analysis and System Design

Finalize requirements, architecture, data model, API contract, threat model,
and implementation backlog. Produce the audit and design documentation.

### Milestone 2 - Development Environment and Cloud Setup

Initialize the repository, environment templates, backend/frontend setup,
provider integration configuration, and reproducible AWS SAM deployment.

### Milestone 3 - Authentication, Resume Upload and Parsing

Harden auth, protected routes, file validation, S3 upload status, parsing,
candidate profile extraction, and deletion/download authorization.

### Milestone 4 - AI Analysis, Chatbot, History and Dashboard

Implement optional real AI analysis, deterministic fallback, ranking,
shortlisting, chatbot authorization, upload history, and live dashboard data.

### Milestone 5 - Integration, Optimization and Security

Add integration coverage, pagination, audit/security controls, dependency
review, performance tuning, and deployment hardening.

### Milestone 6 - Testing and Deployment with AWS SAM

Run unit, integration, security, frontend, and deployment verification; publish
documentation and deliver verified release status.
