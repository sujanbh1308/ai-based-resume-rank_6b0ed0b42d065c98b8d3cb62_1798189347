# Shortlist: AI-Based Resume Ranking and Candidate Filtering Platform

A serverless platform on AWS that accepts resumes, parses and analyzes them, ranks candidates against a job, and
gives recruiters a dashboard and chatbot. Built for the AWS Global Certification project.

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS 4, React Router (hosted on S3 + CloudFront) |
| API | Amazon API Gateway (HTTP API) |
| Compute | AWS Lambda (Python 3.12): auth, upload, parser, resumes, jobs, chatbot |
| Storage | Amazon S3 (resumes, pre-signed POST uploads) |
| Database | Amazon DynamoDB (users, resumes + history, jobs) |
| Security | JWT (PyJWT), bcrypt, IAM least-privilege roles, S3 encryption and public-access block, API throttling |
| Monitoring | CloudWatch Logs, metric filter, alarms, dashboard, X-Ray tracing, API access logs |
| IaC / deploy | AWS SAM (`template.yaml`) |

## Folder layout

```
template.yaml          AWS SAM template (all infrastructure)
backend/
  common/              http (JWT, errors), aws helpers, parsing, analysis, chat logic
  handlers/            auth, upload, parser, resumes, jobs, chatbot (one Lambda each)
frontend/              React app (Vite + Tailwind)
tests/                 unit/, integration/ (moto), perf/latency.py
samples/               five demo resumes (PDF, DOCX, TXT)
docs/                  requirements, architecture, testing report, team plan
deploy.sh / deploy.ps1 one-command deploy (backend + frontend)
```

## Prerequisites

1. AWS account and an IAM user/role you can deploy with, then run `aws configure`
2. [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html), Python 3.12, Node 18+
3. Docker is only needed if `sam build` fails on the `bcrypt` wheel (then set `USE_CONTAINER=1`)

## Deploy (about 10 minutes)

```bash
./deploy.sh            # macOS / Linux / Git Bash
# or in PowerShell:    .\deploy.ps1
```

The script builds and deploys the stack (`resume-ai` in `ap-south-1`; override with `STACK` and `AWS_REGION`),
builds the React app with the new API URL, uploads it to S3 and invalidates CloudFront. It prints the site URL.
Use a lowercase stack name because it becomes part of an S3 bucket name.

To delete everything: empty both S3 buckets, then `sam delete --stack-name resume-ai`.

## Run locally

```bash
# Backend tests (no AWS account needed, AWS is mocked)
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest

# Frontend against a deployed API
cd frontend
cp .env.example .env.local        # put your ApiUrl in it
npm install && npm run dev        # http://localhost:5173 is already allowed by CORS
```

On Windows, `setup.ps1` creates the Python virtual environment, installs
backend/frontend dependencies, and copies `.env.example` to the ignored local
`.env` file:

```powershell
.\setup.ps1
```

## Try it

1. Register, log in, open **Upload** and drop the files from `samples/`
2. Open **Jobs**, create "Backend Engineer" with skills `Python, AWS, Lambda, DynamoDB` and 3 years
3. Open **Candidates**, rank for that job, tick two candidates and press **Compare**
4. Click **Ask assistant**: "Who knows Python and AWS?", "Top 3 candidates for Backend Engineer"

## API

All routes except `/auth/*` need `Authorization: Bearer <jwt>`.

| Route | Purpose |
|---|---|
| `POST /auth/register`, `POST /auth/login` | Create account / log in, returns JWT |
| `POST /upload-url` | Creates a PENDING record and returns a pre-signed S3 POST |
| `GET /resumes`, `GET /resumes/{id}` | Upload history and candidate detail |
| `GET /resumes/{id}/download`, `DELETE /resumes/{id}` | Download original (pre-signed GET) / delete |
| `GET /rank?jobId=&minScore=&minExperience=&skills=` | Ranked, filtered candidates |
| `GET /stats` | Dashboard figures |
| `POST /jobs`, `GET /jobs`, `DELETE /jobs/{id}` | Job profiles |
| `POST /chat` | Chatbot assistant |

See `docs/ARCHITECTURE.md` for the flow and design decisions and `docs/TEAM_PLAN.md` for how to split the work.

Additional project documentation:

- `PROJECT_AUDIT.md`
- `docs/final-project-report.md`
- `docs/database-schema.md`
- `docs/api-documentation.md`
- `docs/aws-setup.md`
- `docs/deployment-guide.md`
- `docs/TESTING.md`
- `docs/GITHUB_SETUP.md`
