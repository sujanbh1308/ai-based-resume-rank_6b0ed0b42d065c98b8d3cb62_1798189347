# Architecture

```mermaid
flowchart LR
  U[Recruiter browser<br/>React app] -->|HTTPS| AMP[AWS Amplify Hosting]
  U -->|JWT, JSON| API[API Gateway<br/>HTTP API]
  API --> A[Lambda: auth]
  API --> UP[Lambda: upload-url]
  API --> R[Lambda: resumes]
  API --> J[Lambda: jobs]
  API --> C[Lambda: chat]
  A --> DU[(DynamoDB Users)]
  UP --> DR[(DynamoDB Resumes)]
  R --> DR
  R --> DJ[(DynamoDB Jobs)]
  J --> DJ
  C --> DR
  U -->|pre-signed POST| RB[(S3 resume bucket)]
  RB -->|ObjectCreated event| P[Lambda: parser]
  P --> DR
  A & UP & R & J & C & P -.-> CW[CloudWatch Logs, metrics, alarms]
```

## Resume flow
1. The user logs in. `auth` verifies the password with bcrypt and returns a JWT (8 hours).
2. The browser calls `POST /upload-url` with the file name. `upload` validates the extension, creates a `PENDING`
   record in DynamoDB and returns a pre-signed POST limited to that exact key, content type and 5 MB.
3. The browser uploads the file directly to S3 (`uploads/{userId}/{resumeId}/{file}`).
4. S3 fires an `ObjectCreated` event. `parser` downloads the file, extracts text, runs the analysis, and updates the
   record to `PROCESSED` (or `FAILED` with a reason).
5. The React app polls `GET /resumes/{id}` until the status changes, then the dashboard, candidate ranking and
   chatbot read the stored results.
6. `GET /rank` scores each resume against a job: 55% required-skill coverage, 25% experience versus the minimum,
   20% keyword similarity between the job description and the resume. Without a job, the profile score is used
   (skills 50, experience 25, education 15, contact details 10).

## DynamoDB tables
| Table | Key | Main attributes |
|---|---|---|
| Users | `email` | userId, name, passwordHash, createdAt |
| Resumes | `userId` + `resumeId` | filename, s3Key, status, uploadedAt, processedAt, name, email, phone, education, experienceYears, skills, insights, score, rawText, errorMessage |
| Jobs | `userId` + `jobId` | title, description, requiredSkills, minExperience |

## Security controls
| Area | Control |
|---|---|
| Passwords | bcrypt (cost 12), 8-72 characters with letter and number, uniform "invalid credentials" error and dummy hash check so response time does not reveal which emails exist |
| Sessions | HS256 JWT with `exp`; algorithm pinned on verify; `none` algorithm and tampered tokens rejected (unit tested) |
| Authorization | User id always comes from the verified token, never from the request, so users cannot read each other's data (integration tested) |
| Upload | Pre-signed POST with fixed key, content type and size range; 5 minute expiry; file names sanitised |
| S3 | Block public access, AES-256 encryption, TLS-only bucket policy, CORS limited to the Amplify site and localhost |
| IAM | One inline policy per function granting only the DynamoDB actions and S3 prefix it needs (see table below) |
| API | Throttling (25 rps default, 5 rps on login/register), CORS allow-list, no stack traces in responses |
| Frontend | Served over HTTPS by AWS Amplify Hosting; hash-based routing so page refresh works without server rewrites |

### IAM permissions by function
| Function | DynamoDB | S3 |
|---|---|---|
| auth | Users: PutItem, GetItem | none |
| upload | Resumes: PutItem | PutObject on `uploads/*` |
| parser | Resumes: GetItem, UpdateItem | GetObject on `uploads/*` |
| resumes | Resumes: Query, GetItem, DeleteItem; Jobs: GetItem | GetObject, DeleteObject on `uploads/*` |
| jobs | Jobs: PutItem, Query, DeleteItem | none |
| chat | Resumes, Jobs: Query | none |

## Monitoring
- All Lambdas log to one CloudWatch log group (14-day retention); API Gateway access logs go to a second group
- A metric filter counts log lines containing `ERROR`; alarm when 3 or more occur in 5 minutes
- Alarm on any parser Lambda error
- Dashboard `resume-ai-overview`: API requests and 4xx/5xx, p50/p95 latency, parser invocations/errors/duration, app errors
- X-Ray active tracing on all functions

## Hosting
The React build is deployed to AWS Amplify Hosting (zip deployment) in ap-southeast-2. CloudFront was not used in this account; the SAM template keeps it optional.

## Cost notes
Everything is pay-per-use. For a student project (a few hundred requests and resumes) the monthly bill is typically
well under 1 USD, mostly CloudWatch and Amplify. Costs are controlled by on-demand DynamoDB, 14-day log retention and an S3 rule that aborts incomplete uploads. Set an AWS Budget
alert as a safeguard.

## Scaling and future work
- Textract for scanned resumes, Amazon Bedrock for an LLM-backed chatbot and richer insights
- SQS between S3 and the parser for retry and dead-letter handling at high volume
- Cognito or Secrets Manager rotation for production-grade identity
- Custom domain with ACM and Route 53, AWS WAF
