# Requirements Specification

This document lists what the platform must do and how each requirement was met and verified. The baseline requirements from the project brief are in `docs/REQUIREMENTS_BASELINE.md`.

## 1. Scope

**In scope:** a serverless web application on AWS where a recruiter registers, uploads PDF or DOCX resumes, sees them parsed and analysed, ranks and compares candidates against job requirements, asks a chatbot questions about their candidates, and monitors the system.

**Out of scope (future work):** OCR for scanned resumes, a large language model for analysis and chat, email notifications, multi-recruiter team accounts.

## 2. Users

| User | Needs |
|---|---|
| Recruiter | Upload resumes, see candidate details and scores, rank against a job, compare candidates, ask questions, keep upload history |
| Administrator / developer | Deploy the system, monitor errors and latency, keep data secure |

## 3. Functional requirements

| ID | Requirement | Status | Verified by |
|---|---|---|---|
| FR1 | Register and log in with a password that has at least 8 characters, a letter and a number; passwords are hashed with bcrypt and sessions use JWT | Done | Automated tests; UAT1, UAT2 |
| FR2 | Upload PDF or DOCX files up to 5 MB straight to S3 through a pre-signed URL; reject other file types | Done | Automated tests; UAT3, UAT4 |
| FR3 | Parse each resume automatically and extract name, email, phone, education, experience and skills | Done | Unit tests; UAT3 |
| FR4 | Score each candidate (profile score) and generate improvement suggestions | Done (rule-based) | Unit tests; UAT5 |
| FR5 | Store results, status and upload history in DynamoDB | Done | Integration tests; UAT5 |
| FR6 | Create job descriptions with required skills and rank candidates against a job | Done | Unit and integration tests; UAT6 |
| FR7 | Filter by must-have skills, education, minimum score and years; search; compare candidates side by side; shortlist | Done | UAT7, UAT8 |
| FR8 | Chatbot that answers questions about the user's own resumes and explains which required skills match or are missing | Done (rule-based) | Unit tests; UAT9 |
| FR9 | Dashboard with totals, most common skills and upload history | Done | UAT5 |
| FR10 | Download the original resume and delete a candidate | Done | UAT10 |
| FR11 | Each user can see only their own data | Done | Integration test `test_users_cannot_see_each_others_data`; UAT12 |
| FR12 | Log errors and metrics to CloudWatch with alarms and a dashboard | Done | CloudWatch dashboard `resume-ai-overview` |

## 4. Non-functional requirements

| ID | Requirement | Status | Notes |
|---|---|---|---|
| NFR1 | Security: bcrypt hashing, JWT with expiry, least-privilege IAM, private S3 bucket, HTTPS | Done | See `docs/ARCHITECTURE.md` and the security checks in `docs/TESTING.md` |
| NFR2 | Scalability: no servers to manage; capacity grows with demand | Done | Lambda, API Gateway, DynamoDB on-demand and S3 |
| NFR3 | Performance: warm response time under 800 ms at p95; parser under 3 s per resume | Partly met | Parser about 0.8 s. Client-side times measured from India to Sydney were about 1.1 s to 1.7 s, mostly network distance and bcrypt on login |
| NFR4 | Reliability: failed parses are recorded with a reason; alarms on parser errors | Done | Integration test `test_failed_parse_is_recorded` |
| NFR5 | Usability: responsive React interface with clear error messages | Done | UAT1, UAT4 |
| NFR6 | Maintainability: infrastructure as code with AWS SAM, automated tests, documentation | Done | `template.yaml`, 38 tests |
| NFR7 | Cost: pay-per-use services, short log retention | Done | See cost notes in `docs/ARCHITECTURE.md` |

## 5. Constraints and assumptions

- The backend is deployed in the AWS region ap-southeast-2 (Sydney)
- The AWS account is governed by an organisation policy; CloudFront and some Amplify operations are not available to the deployment user, so the frontend is hosted with AWS Amplify (console zip upload)
- Resume analysis is rule-based (skill dictionary, regular expressions and scoring formulas); no external AI service is enabled in the deployed stack
- Only PDF and DOCX files with selectable text are supported

## 6. Scoring rules

- **Job match score:** 55% required-skill coverage, 25% experience against the job's minimum, 20% keyword similarity between the job description and the resume
- **Profile score (no job selected):** skills 50, experience 25, education 15, contact details 10
