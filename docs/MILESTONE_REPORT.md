# Milestone Report

This report follows the six milestones and twelve tasks on the project board.

## Summary

| Milestone | Week | Status |
|---|---|---|
| 1. Requirements analysis and system design | 1 | Complete |
| 2. Development environment and cloud setup | 1 | Complete |
| 3. Authentication, resume upload and parsing | 1 | Complete |
| 4. AI analysis, chatbot, history and dashboard | 2 | Complete |
| 5. Integration, optimisation and security | 2 | Complete |
| 6. Testing and deployment with AWS SAM | 2 | Complete |

## Milestone 1: Requirements analysis and system design

| Task | Outcome | Evidence |
|---|---|---|
| 1.1 Define the problem and requirements | Functional and non-functional requirements listed and linked to tests | `docs/REQUIREMENTS.md`, `docs/REQUIREMENTS_BASELINE.md` |
| 1.2 Design the cloud architecture | Serverless design with React, API Gateway, Lambda, S3, DynamoDB, CloudWatch and JWT authentication | `docs/ARCHITECTURE.md` (diagram and tables) |

## Milestone 2: Development environment and cloud setup

| Task | Outcome | Evidence |
|---|---|---|
| 2.1 Set up AWS and development tools | AWS account access, AWS CLI, SAM CLI, Python 3.11, Node.js | `docs/aws-setup.md` |
| 2.2 Create the project structure and configuration | Modular backend (`handlers`, `common`), React frontend, SAM template, tests | Repository on GitHub, `docs/GITHUB_SETUP.md` |

## Milestone 3: Authentication, resume upload and parsing

| Task | Outcome | Evidence |
|---|---|---|
| 3.1 Build user authentication | Registration and login with bcrypt and JWT; password rules enforced | Unit and integration tests; UAT1, UAT2 |
| 3.2 Build resume upload and parsing | Pre-signed S3 uploads; the parser Lambda extracts candidate details | UAT3, UAT4; network log showing a direct S3 upload |

## Milestone 4: AI analysis, chatbot, history and dashboard

| Task | Outcome | Evidence |
|---|---|---|
| 4.1 Build resume analysis and history | Skill extraction, scoring, insights and job matching stored in DynamoDB | `backend/common/analysis.py`; UAT5, UAT6 |
| 4.2 Build the chatbot and dashboard | Chatbot answers ranking and skill questions with matched and missing skills; dashboard shows totals and history | UAT5, UAT9 |

## Milestone 5: Integration, optimisation and security

| Task | Outcome | Evidence |
|---|---|---|
| 5.1 Integrate and optimise the system | Frontend, API Gateway, Lambda, S3 and DynamoDB working end to end; Lambda memory raised from 512 MB to 1024 MB, reducing login time from about 2.2 s to 1.7 s | Latency results in `docs/TESTING.md` |
| 5.2 Secure the platform and handle errors | Least-privilege IAM per function, private S3 bucket, input validation, clear error messages, CloudWatch logs, alarms and dashboard | IAM policy screenshots, CloudWatch dashboard, `docs/ARCHITECTURE.md` |

## Milestone 6: Testing and deployment with AWS SAM

| Task | Outcome | Evidence |
|---|---|---|
| 6.1 Test the platform | 38 automated tests pass; acceptance tests run on the deployed site; latency and access-control checks recorded | `docs/TESTING.md` |
| 6.2 Deploy with AWS SAM | Backend deployed as stack `resume-ai` in ap-southeast-2; frontend hosted on AWS Amplify at https://resume-ai.amplify.app | `docs/deployment-guide.md` |

## Deliverables

| Deliverable | Status | Location |
|---|---|---|
| Requirements and architecture document | Complete | `docs/REQUIREMENTS.md`, `docs/ARCHITECTURE.md` |
| Configured cloud and development environment | Complete | `docs/aws-setup.md` |
| Authentication, upload and parsing module | Complete | `backend/handlers`, `backend/common` |
| AI analysis, chatbot and dashboard | Complete | `backend/common`, `frontend/src` |
| Integrated and secured application with source on GitHub | Complete | GitHub repository, `docs/GITHUB_SETUP.md` |
| Testing report and deployed platform | Complete | `docs/TESTING.md`, `docs/deployment-guide.md` |

## Lessons learned

- Network problems on the development laptop caused failed deployments and test runs; a mobile hotspot solved this
- An organisation policy blocked CloudFront and some Amplify command-line operations, so the frontend was hosted through the Amplify console and hash-based routing was used
- Lambda memory also sets CPU power; raising it made bcrypt logins noticeably faster
