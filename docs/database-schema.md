# Database Schema

The platform uses three Amazon DynamoDB tables in on-demand (pay-per-request) mode. DynamoDB is schemaless apart from the keys, so the attributes below describe what the application stores.

## 1. Tables and keys

| Table | Partition key | Sort key | Purpose |
|---|---|---|---|
| Users | `email` | none | Accounts |
| Resumes | `userId` | `resumeId` | One item per uploaded resume, with its analysis |
| Jobs | `userId` | `jobId` | Job descriptions created by a user |

Because the partition key of Resumes and Jobs is `userId`, a query returns only one user's items. The user id always comes from the verified JWT, never from the request, which is how users are kept apart.

## 2. Users

| Attribute | Type | Description |
|---|---|---|
| `email` | string | Login email (key) |
| `userId` | string | Unique user id used in the other tables and in the JWT |
| `name` | string | Display name |
| `passwordHash` | string | bcrypt hash (cost 12); the password itself is never stored |
| `createdAt` | string | Registration time |

## 3. Resumes

| Attribute | Type | Description |
|---|---|---|
| `userId` | string | Owner (key) |
| `resumeId` | string | Resume id (key) |
| `filename` | string | Original file name |
| `s3Key` | string | Object key in the resume bucket (`uploads/{userId}/{resumeId}/{file}`) |
| `status` | string | `PENDING`, `PROCESSED` or `FAILED` |
| `uploadedAt`, `processedAt` | string | Timestamps |
| `name`, `email`, `phone` | string | Extracted candidate details |
| `education` | string | Highest education level found |
| `experienceYears` | number | Years of experience |
| `skills` | list of strings | Skills found |
| `insights` | list of strings | Suggestions and observations |
| `score` | number | Profile score, 0 to 100 |
| `rawText` | string | Extracted resume text |
| `errorMessage` | string | Reason, when `status` is `FAILED` |

### Status lifecycle

1. The upload function creates an item with `status = PENDING`
2. The browser uploads the file to S3, which triggers the parser
3. The parser sets `status = PROCESSED` with the analysis, or `FAILED` with an error message

### Example item (made-up candidate)

```
userId: u-1a2b3c
resumeId: r-9f8e7d
filename: priya_sharma.pdf
status: PROCESSED
name: Priya Sharma
education: Master's
experienceYears: 7
skills: [Python, AWS, Lambda, DynamoDB, ...]
score: 100
```

## 4. Jobs

| Attribute | Type | Description |
|---|---|---|
| `userId` | string | Owner (key) |
| `jobId` | string | Job id (key) |
| `title` | string | Job title |
| `description` | string | Job description, used for keyword similarity |
| `requiredSkills` | list of strings | Required skills (detected automatically from the description when left empty) |
| `minExperience` | number | Minimum years of experience |

## 5. Access patterns

| Operation | Table | How |
|---|---|---|
| Register | Users | Put item (rejected if the email exists) |
| Log in | Users | Get item by `email`, then verify the bcrypt hash |
| Create upload record | Resumes | Put item |
| Save analysis | Resumes | Update item |
| List a user's resumes | Resumes | Query by `userId` |
| Show or delete one resume | Resumes | Get or delete item by `userId` and `resumeId` |
| Save, list or delete jobs | Jobs | Put, query by `userId`, delete |
| Ranking and chatbot | Resumes and Jobs | Query by `userId`, then score in the Lambda function |

## 6. Security

- Items are encrypted at rest by DynamoDB
- Each Lambda function can use only the actions it needs on the tables it needs (see `docs/ARCHITECTURE.md`)
- Passwords are stored only as bcrypt hashes
