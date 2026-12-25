# Final Project Report

**Project:** AI-Based Resume Ranking and Candidate Filtering Platform ("Shortlist")
**Team:** Sujan Basavaraj Huded (Team Leader), Aman M C, Veeresh S M, Syed Sanaullah
**Live site:** https://resume-ai.amplify.app
**Source code:** https://github.com/sujanbh1308/AI-Resume-Ranking-Platform (private)
**Region:** AWS ap-southeast-2 (Sydney)

## 1. Project outcome

The platform is a serverless web application on AWS. Recruiters register, log in, upload resumes (PDF or DOCX) directly to Amazon S3, and see each resume parsed and analysed, ranked against job requirements, compared, and queried through a chatbot. The backend is deployed with AWS SAM, the React frontend is hosted on AWS Amplify, and CloudWatch monitors the system. All 38 automated tests pass, and the main features were verified on the deployed site.

## 2. Implemented capabilities

- Registration and login with bcrypt password hashing and JWT-protected APIs
- PDF and DOCX uploads straight to S3 through pre-signed POST URLs, with size and file-type validation
- Upload history and processing status stored in DynamoDB
- Resume parsing: name, email, phone, education, experience, skills and insights
- Candidate scoring: a general profile score, and a job match score (55% required skills, 25% experience, 20% keyword similarity)
- Job creation, ranking by job, filtering (must-have skills, education, minimum score, minimum years), search and side-by-side comparison
- A chatbot that answers questions about the user's own analysed resumes (rankings, skills, experience) and explains which required skills each candidate matches or lacks
- A dashboard with live totals, most common skills, upload history and upload activity
- Per-user data isolation: each user sees only their own resumes and jobs

## 3. Architecture

See `docs/ARCHITECTURE.md` for the full diagram and tables.

| Layer | AWS service | Role |
|---|---|---|
| Frontend | AWS Amplify Hosting | Serves the React (Vite, Tailwind) app over HTTPS |
| API | API Gateway (HTTP API) | Routes requests to Lambda functions, with throttling and a CORS allow-list |
| Compute | AWS Lambda (Python 3.11) | Functions for auth, upload URL, resumes, jobs, chat and the S3-triggered parser |
| Storage | Amazon S3 | Private resume bucket with block-public-access |
| Database | Amazon DynamoDB | Users, Resumes and Jobs tables |
| Security | IAM | One least-privilege policy per function |
| Monitoring | CloudWatch | Logs, metric filter, alarms and the `resume-ai-overview` dashboard |
| Deployment | AWS SAM / CloudFormation | The whole backend is defined in `template.yaml` |

**Resume flow:** the browser requests a pre-signed URL, uploads the file straight to S3, S3 triggers the parser Lambda, the parser writes the analysis to DynamoDB, and the dashboard, ranking and chatbot read the stored results.

## 4. Screenshots of features

### 4.1 Registration and login

A weak password is rejected with a clear message.

![Weak password rejected](screenshots/uat1-weak-password.png)

### 4.2 Resume upload and parsing

Uploaded resumes move to Done and receive a profile score. A file that is not a PDF or DOCX is rejected.

![Uploads completed](screenshots/uat3-upload-done.png)

![Invalid file rejected](screenshots/uat4-invalid-file.png)

The upload goes straight to S3 through a pre-signed URL (the browser network log shows the `upload-url` request followed by the direct S3 upload).

![Pre-signed upload in the browser network log](screenshots/presigned-upload-network.png)

### 4.3 Dashboard and upload history

![Dashboard totals and most common skills](screenshots/uat5-dashboard.png)

![Upload history](screenshots/uat5-upload-history.png)

### 4.4 Job ranking, filtering and comparison

A job is created with its required skills.

![Backend Engineer job](screenshots/jobs.png)

Candidates are ranked by how many required skills they have. Filled squares show skills present and hollow squares show missing skills.

![Ranking for Backend Engineer](screenshots/uat6-ranking.png)

Filtering by a must-have skill and a minimum score.

![Filtered candidates](screenshots/uat7-filter.png)

Two candidates compared side by side.

![Compare candidates](screenshots/uat8-compare.png)

### 4.5 Chatbot

![Chatbot: who knows Python and AWS](screenshots/uat9-chatbot.png)

## 5. Deployment

- **Backend:** `sam build` and `sam deploy` deploy stack `resume-ai` to ap-southeast-2 (API Gateway, six Lambda functions, S3, DynamoDB, CloudWatch)
- **Frontend:** the Vite build is deployed as a zip to AWS Amplify Hosting, using hash-based routing so page refresh works
- **CloudFront:** not used in this account; the SAM template keeps it optional

![Amplify deployments](screenshots/amplify-deployments.png)

## 6. Monitoring

The `resume-ai-overview` CloudWatch dashboard shows API requests and errors, API latency, parser Lambda invocations and duration, and application errors. Alarms cover parser errors and application errors.

![CloudWatch dashboard](screenshots/cloudwatch-dashboard.png)

## 7. Verification evidence

- **Automated tests:** 38 passed (unit and integration, AWS mocked with moto). See `docs/TESTING.md`.
- **Acceptance tests:** run on the deployed site (see `docs/TESTING.md`, section 2)
- **Performance:** measured from India against Sydney (login p50 about 1.7 s, other endpoints about 1.1 s, cold start 2.9 s). Raising Lambda memory from 512 MB to 1024 MB improved login from about 2.2 s to 1.7 s.
- **Security checks:** passwords stored as bcrypt hashes in DynamoDB; uploads use pre-signed POST URLs; requests without a token return 401; a second account sees none of the first account's data; the parser role has no administrator access

The parser Lambda role has only the permissions it needs.

![IAM role for the parser function](screenshots/iam-parser-role.png)

![Parser inline policy](screenshots/iam-parser-policy.png)

## 8. Security

- bcrypt (cost 12) password hashing; JWT with expiry and a pinned algorithm
- User id is taken from the verified token, never from the request
- Private S3 bucket (block public access), encryption at rest, TLS-only policy
- Least-privilege IAM policies per Lambda function
- API throttling and a CORS allow-list limited to the Amplify site and localhost
- Secrets are kept out of the repository (`.gitignore` blocks `.env.local`, `.jwt-secret` and key files; tracked files were checked before pushing)

## 9. Limitations and future work

- Resume analysis and the chatbot are rule-based. The candidate panel shows "Source: Deterministic fallback", because the optional Gemini integration was not enabled in the deployed stack.
- Scanned or image-only PDFs are not supported (no OCR); Amazon Textract would address this
- JWT secret management is basic; AWS Secrets Manager with rotation is recommended for production
- No queue-based retry for failed parses; Amazon SQS with a dead-letter queue is recommended at scale
- Client-side response times exceed the 800 ms target from India to Sydney because of network distance and bcrypt on login
- Amazon Bedrock could power a more capable chatbot and richer candidate insights

## 10. Conclusion

The project meets its objectives: a secure serverless platform on AWS that uploads, parses and analyses resumes, stores candidate data safely, and gives recruiters fast insights through a ranked dashboard and a chatbot. It was built with AWS SAM, hosted on Amplify, monitored with CloudWatch, and verified with automated, acceptance and security tests. The documented limitations describe what would be needed to take it from a working demonstration to production.

## 11. Team contributions

| Member | Role | Contribution |
|---|---|---|
| Sujan Basavaraj Huded (Team Leader) | Backend deployment and integration | Deployed the serverless backend with AWS SAM (API Gateway, Lambda, DynamoDB, S3); tuned Lambda memory; hosted the frontend on AWS Amplify; set up the GitHub repository; ran the integration, performance and acceptance tests |
| Aman M C | Authentication and upload | Implemented registration and login with bcrypt and JWT; built the pre-signed S3 upload flow and file validation |
| Veeresh S M | Resume analysis and chatbot | Built resume parsing, skill extraction, candidate scoring, job matching and the chatbot |
| Syed Sanaullah | Frontend and documentation | Built the React dashboard, ranking and comparison screens; wrote the architecture, testing and final reports |

All members took part in design reviews, testing and the final demonstration.
