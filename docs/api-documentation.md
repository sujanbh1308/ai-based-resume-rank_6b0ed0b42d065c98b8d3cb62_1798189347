# API Documentation

The backend is an Amazon API Gateway HTTP API in front of AWS Lambda functions. All requests and responses use JSON, except the file upload, which goes straight to Amazon S3.

**Base URL:** the `ApiUrl` value printed by `sam deploy` (form: `https://<api-id>.execute-api.ap-southeast-2.amazonaws.com`)

## 1. Authentication

- `POST /auth/register` and `POST /auth/login` are public
- Every other route needs the JWT returned by login, sent in the `Authorization` header (`Authorization: Bearer <token>`)
- The token expires after 8 hours
- The user is always identified from the verified token, never from a field in the request, so a user can reach only their own resumes and jobs
- A missing, tampered or expired token returns **401**

## 2. Routes

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/auth/register` | No | Create an account |
| POST | `/auth/login` | No | Log in and receive a JWT |
| POST | `/upload-url` | Yes | Create a resume record and return a pre-signed S3 upload |
| GET | `/resumes` | Yes | List the user's resumes with status and analysis |
| GET | `/resumes/{id}` | Yes | Get one resume, including its analysis and status |
| DELETE | `/resumes/{id}` | Yes | Delete a resume and its stored file |
| PUT | `/resumes/{id}/shortlist` | Yes | Mark or unmark a candidate as shortlisted |
| GET | `/resumes/{id}/download` | Yes | Get a temporary link to download the original file |
| GET | `/rank` | Yes | Rank the user's candidates, by profile score or against a job |
| GET | `/stats` | Yes | Dashboard totals, most common skills and upload counts |
| POST | `/jobs` | Yes | Create a job with required skills |
| GET | `/jobs` | Yes | List the user's jobs |
| DELETE | `/jobs/{id}` | Yes | Delete a job |
| POST | `/chat` | Yes | Ask the chatbot a question about the user's resumes |

## 3. Route details

### POST /auth/register

Body: `name`, `email`, `password`. The password must have 8 to 72 characters with at least one letter and one number. The password is stored only as a bcrypt hash. An invalid request returns an error message that the app shows to the user (for example, "Password needs at least 8 characters with a letter and a number.").

### POST /auth/login

Body: `email`, `password`. On success the response contains the JWT and the user's name. Wrong credentials always return the same "invalid credentials" error, whether or not the email exists. Registration and login are throttled more strongly than other routes (5 requests per second, against 25).

### POST /upload-url

Body: the file name of the resume. The function accepts only PDF and DOCX extensions, creates a resume record with status `PENDING`, and returns **201** with the details of a pre-signed S3 POST. The browser then sends the file directly to S3 (S3 answers **204**). The pre-signed POST allows exactly one key, one content type and a size of up to 5 MB, and expires after 5 minutes. When the upload completes, S3 triggers the parser function, which sets the status to `PROCESSED` or `FAILED`.

### GET /resumes and GET /resumes/{id}

Return the stored items: file name, status, upload time, candidate name, email, phone, education, years of experience, skills, insights and profile score (and the error message when the status is `FAILED`). The app polls `GET /resumes/{id}` after an upload until the status changes. Asking for another user's resume returns **404**.

### DELETE /resumes/{id}

Removes the record and the stored file. The candidate disappears from the list.

### PUT /resumes/{id}/shortlist

Sets the shortlisted flag used by the dashboard's Shortlisted count.

### GET /resumes/{id}/download

Returns a short-lived link for downloading the original file.

### GET /rank

Returns the user's processed candidates in ranked order. Without a job, the ranking uses the profile score. With a job (the app passes the selected job), each candidate gets a match score from 0 to 100, made up of 55% required-skill coverage, 25% experience against the job's minimum, and 20% keyword similarity. Each entry includes the match score, the list of matched required skills and the list of missing required skills, which the app shows as filled and hollow squares. Filters (must-have skills, education, minimum score, minimum years) and search are applied in the app.

### GET /stats

Returns the totals for the dashboard: resumes uploaded, candidates, analysed, failed, shortlisted, average profile score, most common skills and uploads per day.

### POST /jobs, GET /jobs, DELETE /jobs/{id}

A job has a title, a description, a list of required skills and a minimum number of years of experience. When the skill list is left empty, skills are detected automatically from the description. Invalid input (for example a missing title) returns an error message.

### POST /chat

Body: the user's message. Response: a `reply` text and a `candidates` list of cards (resume id, name and score) that the app shows under the reply. The chatbot is rule-based and understands these kinds of questions:

| Question type | Example |
|---|---|
| Top candidates, optionally for a job | "Top 3 candidates", "Top 5 candidates for Backend Engineer" |
| Who has certain skills | "Who knows Python and AWS?" |
| Experience filter | "Candidates with 3+ years of experience" |
| One candidate | "Tell me about Priya" |
| Compare two candidates | "Compare Priya and Rahul" |
| Most common skills | "What are the most common skills?" |
| Counts | "How many resumes have been uploaded?" |

For job rankings the reply also lists, for each candidate, which required skills are matched and which are missing. Anything else returns a help message with these examples.

## 4. Status codes

| Code | Meaning |
|---|---|
| 200 | Success |
| 201 | Upload record created (`/upload-url`) |
| 400 | Invalid input, such as malformed JSON, a weak password or an unsupported file type |
| 401 | Missing, invalid, tampered or expired token, or wrong login |
| 404 | The resume or job does not exist, or belongs to another user |
| 429 | Too many requests (API throttling) |
| 5xx | Server error; details are in CloudWatch logs, and responses never include stack traces |

## 5. Limits and security

- Throttling: 25 requests per second by default, 5 per second on register and login
- Uploads: PDF or DOCX, up to 5 MB, uploaded directly to S3 with a 5-minute pre-signed POST
- CORS: only the hosted site and `localhost` are allowed, and only the `Content-Type` and `Authorization` headers
- All traffic uses HTTPS

## 6. Quick test

```
# without a token the API must refuse
curl.exe -i <ApiUrl>/resumes
```

The response should be **401**.
