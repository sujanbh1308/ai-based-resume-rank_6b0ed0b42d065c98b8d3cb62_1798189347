# GitHub Setup

The source code is kept in a private GitHub repository: https://github.com/sujanbh1308/AI-Resume-Ranking-Platform

## 1. Create the repository

1. On github.com choose **New repository**
2. Name it `AI-Resume-Ranking-Platform`
3. Set visibility to **Private**
4. Leave **Add README**, **.gitignore** and **license** switched off, because the project already has its own files

## 2. Keep secrets out of the repository

The `.gitignore` file excludes build output and anything that may hold secrets:

```
node_modules/
dist/
.aws-sam/
.venv/
__pycache__/
.pytest_cache/
.jwt-secret
.env
.env.local
.env.production
.env.*.local
*.pem
*.key
*.pyc
site.zip
```

Only the example files (`.env.example` and `frontend/.env.example`) are committed.

Before the first push, check which files are staged:

```
git add .
git ls-files | Select-String -Pattern 'env|jwt|\.zip|\.pem|\.key|samconfig'
```

Only the two `.env.example` files and `samconfig.toml` (deployment settings, no secrets) should appear. After pushing, search the history for AWS access keys:

```
git log --all -p | Select-String -Pattern "AKIA[0-9A-Z]{16}"
```

It should print nothing.

## 3. First push

```
git init
git branch -M main
git add .
git commit -m "AI Resume Ranking Platform: serverless AWS app"
git remote add origin https://github.com/sujanbh1308/AI-Resume-Ranking-Platform.git
git push -u origin main
```

## 4. Daily workflow

```
git pull
# make changes, run the tests
python -m pytest tests -q
git add .
git commit -m "Short description of the change"
git push
```

## 5. Add team members

In the repository go to **Settings, Collaborators, Add people**, and add Aman M C, Veeresh S M and Syed Sanaullah by their GitHub usernames.

## 6. Repository layout

| Folder or file | Contents |
|---|---|
| `backend/handlers` | Lambda entry points (auth, upload, parser, resumes, jobs, chat) |
| `backend/common` | Shared logic (analysis, parsing, chat, AWS helpers) |
| `frontend` | React (Vite and Tailwind) application |
| `tests` | Unit, integration and performance tests |
| `docs` | Architecture, requirements, testing, deployment and project reports |
| `samples` | Sample resumes for testing |
| `template.yaml`, `samconfig.toml` | AWS SAM infrastructure and deployment settings |

## 7. Privacy

Do not commit real resumes or screenshots that show real people's details. The `samples` folder contains made-up candidates for demonstrations.
