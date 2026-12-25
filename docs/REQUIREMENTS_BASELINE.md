# Requirements Baseline (Project Brief)

This document records the requirements given in the project brief, so the final system can be checked against them.

**Project:** AI-Based Resume Ranking and Candidate Filtering Platform
**Category:** Technology (AWS certification project)
**Duration in the brief:** 1 week (milestones are scheduled across weeks 1 and 2)
**Team size in the brief:** 4 to 6 members (our team has 4)

## 1. Project overview

A cloud-based, AI-driven platform that automates resume screening and candidate evaluation on AWS. Users register and log in with JWT and bcrypt security and upload resumes from a React (Vite and Tailwind) web app directly to Amazon S3 using pre-signed URLs. AWS Lambda functions behind API Gateway parse each resume, extract skills and candidate details and generate analysis results. These are stored in DynamoDB with upload history and shown on an interactive dashboard with a chatbot assistant. CloudWatch monitors the system and AWS SAM deploys the serverless backend.

## 2. Problem statement

Recruiters receive thousands of resumes, and screening them by hand is slow, repetitive and prone to human error. Many hiring systems also lack real-time processing, secure document storage, centralised candidate history and intelligent assistance. The task is to build a scalable, secure, serverless platform on AWS that automatically uploads, parses and analyses resumes, stores candidate data safely and gives recruiters fast insights through a dashboard and chatbot.

## 3. Objectives

| # | Objective | Bloom's level |
|---|---|---|
| 1 | Identify the AWS services in the platform (S3, Lambda, API Gateway, DynamoDB, IAM, CloudWatch, AWS SAM) | Remember |
| 2 | Explain the serverless resume processing flow, from upload through parsing, analysis, storage and dashboard | Understand |
| 3 | Implement secure upload and authentication with JWT, bcrypt and S3 pre-signed URLs | Apply |
| 4 | Analyse resumes to generate candidate insights and compare candidates | Analyse |
| 5 | Evaluate performance, security and reliability, including response time and access controls | Evaluate |
| 6 | Build and deploy the full React and Python application on AWS using AWS SAM | Create |

## 4. Milestones

| Milestone | Week |
|---|---|
| 1. Requirements analysis and system design | 1 |
| 2. Development environment and cloud setup | 1 |
| 3. Authentication, resume upload and parsing | 1 |
| 4. AI analysis, chatbot, history and dashboard | 2 |
| 5. Integration, optimisation and security | 2 |
| 6. Testing and deployment with AWS SAM | 2 |

## 5. Deliverables

| Deliverable | Week |
|---|---|
| Requirements and architecture document | 1 |
| Configured cloud and development environment | 1 |
| Authentication, upload and parsing module | 1 |
| AI analysis, chatbot and dashboard | 2 |
| Integrated and secured application (IAM policies, validation, error handling, CloudWatch logging, source code on GitHub) | 2 |
| Testing report and deployed platform (unit, integration and acceptance test results, deployed with AWS SAM) | 2 |

## 6. Evaluation criteria

| Criterion | Weight | What is assessed |
|---|---|---|
| Architecture and cloud setup | 15% | Clear serverless design; correct configuration of S3, Lambda, API Gateway, DynamoDB and IAM |
| Authentication and resume upload | 20% | Working JWT and bcrypt login; secure uploads directly to S3 through pre-signed URLs |
| Resume parsing and AI analysis | 25% | Accurate parsing with Lambda, correct skill extraction, useful insights and evaluation results |
| Chatbot, history and dashboard | 15% | Upload history in DynamoDB; a chatbot that answers resume questions; a clear React dashboard |
| Testing and deployment | 15% | Documented unit, integration and acceptance tests with results; a working AWS SAM deployment |
| Documentation and presentation | 10% | A clear report with architecture diagrams, screenshots of each feature and test, and a well-explained conclusion |

## 7. Where each criterion is met

| Criterion | Evidence in this repository |
|---|---|
| Architecture and cloud setup | `docs/ARCHITECTURE.md`, `template.yaml`, `docs/aws-setup.md` |
| Authentication and resume upload | `backend/handlers/auth.py`, `backend/handlers/upload.py`, UAT1 to UAT4 in `docs/TESTING.md` |
| Resume parsing and AI analysis | `backend/common/parsing.py`, `backend/common/analysis.py`, unit tests in `tests/unit` |
| Chatbot, history and dashboard | `backend/common/chat.py`, `frontend/src/pages/Dashboard.jsx`, UAT5 and UAT9 |
| Testing and deployment | `docs/TESTING.md` (38 automated tests, acceptance tests, latency), `docs/deployment-guide.md` |
| Documentation and presentation | This `docs/` folder and `docs/final-project-report.md` |
