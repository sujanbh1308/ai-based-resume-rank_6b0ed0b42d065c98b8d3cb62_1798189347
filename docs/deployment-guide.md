# Deployment Guide

This guide explains how to deploy the platform from scratch, update it, and remove it.

## 1. Prerequisites

| Tool | Used version | Purpose |
|---|---|---|
| AWS account with a deployment user | - | Hosts the system |
| AWS CLI v2 | 2.43 | Talks to AWS |
| AWS SAM CLI | 1.174 | Builds and deploys the backend |
| Python | 3.11 | Backend runtime and tests |
| Node.js and npm | 24 | Builds the React frontend |
| Git | any | Source control |

Configure the AWS CLI with the deployment user's access key and set the default region to `ap-southeast-2`:

```
aws configure
aws sts get-caller-identity
```

The second command should print the account number without an error. Never commit or share the access key.

## 2. Get the code and run the tests

```
git clone https://github.com/sujanbh1308/AI-Resume-Ranking-Platform.git
cd AI-Resume-Ranking-Platform
pip install -r requirements-dev.txt
python -m pytest tests -q
```

All 38 tests should pass. They use mocked AWS services, so no account is needed.

## 3. Deploy the backend

```
sam build
sam deploy
```

Deployment settings are stored in `samconfig.toml` (stack name `resume-ai`, region `ap-southeast-2`). When it finishes, SAM prints the stack outputs, including `ApiUrl`. The repository also contains helper scripts (`setup.ps1`, `deploy.ps1`, `deploy.sh`) that run these steps and prepare the frontend settings.

The stack creates the API Gateway HTTP API, the Lambda functions, the S3 buckets, the DynamoDB tables, the CloudWatch log group, alarms and dashboard, and the IAM roles.

## 4. Run the frontend locally

```
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The frontend reads the API address from `frontend/.env.local` (copy `frontend/.env.example` to `frontend/.env.local` and put the `ApiUrl` value from the stack outputs in it; the example file shows the variable name).

## 5. Host the frontend on AWS Amplify

1. Build the site and zip its contents:

```
cd frontend
npm run build
cd dist
tar -a -cf ..\site.zip *
cd ..
```

2. In the AWS Console (region ap-southeast-2) open **Amplify**, choose **Create new app**, then **Continue with .zip upload**.
3. Enter the app name `resume-ai`, upload `site.zip`, and save and deploy. Leave "Build" unticked, because the zip is already built.
4. To publish an update later, open the app's **Deployments** page, click **Create deployment**, upload the new zip, choose **My file contains built assets** and the **production** environment.

The app uses hash-based routing (`HashRouter` in `frontend/src/main.jsx`), so refreshing a page such as `/#/candidates` works without server rewrite rules.

## 6. Allow the hosted site in the backend (CORS)

`template.yaml` allows the hosted site's address for both the S3 upload bucket and the API. If the site address changes, update the allowed origins in the two CORS settings and redeploy:

```
sam build
sam deploy
```

## 7. Update the system

| Change | Steps |
|---|---|
| Backend code or `template.yaml` | `python -m pytest tests -q`, then `sam build` and `sam deploy` |
| Frontend code | `npm run build`, zip `dist`, create a new Amplify deployment |

## 8. Verify the deployment

1. Open https://resume-ai.amplify.app and register an account
2. Upload a PDF or DOCX resume and wait for **Done**
3. Create a job, rank candidates, and ask the chatbot a question
4. Open CloudWatch dashboard `resume-ai-overview` to see requests and Lambda activity

## 9. Troubleshooting

| Problem | Likely cause and fix |
|---|---|
| `Connect timeout` or `WinError 10060` during deploy or tests | Network problem on the laptop; reconnect or use a mobile hotspot and retry |
| `No changes to deploy` | The change was not saved, or the template is identical to what is already deployed |
| Login or upload fails on the hosted site but works locally | The hosted address is missing from the CORS settings (section 6) |
| Page shows "not found" on refresh | The app must use hash routing; rebuild and redeploy the frontend |
| `AccessDenied` ... "explicit deny in a service control policy" | An organisation policy blocks that service or region for the deployment user; use the console, or ask the account owner |

## 10. Remove the system

1. Empty the resume and frontend S3 buckets (CloudFormation cannot delete a bucket that still contains files)
2. Delete the stack: `sam delete --stack-name resume-ai --region ap-southeast-2`
3. Delete the Amplify app in the console
4. Deactivate and delete the deployment user's access key in IAM
