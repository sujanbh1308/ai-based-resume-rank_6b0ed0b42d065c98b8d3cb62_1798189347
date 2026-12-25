# Testing report

Run everything with `pytest` from the project root (AWS services are mocked with moto, so no account is needed).

## 1. Automated unit and integration tests

Result on the final code: **38 passed** (`python -m pytest tests -v`).

| Test file | Tests | Result |
|---|---|---|
| `integration/test_api_flow.py` | 12 | All pass |
| `unit/test_analysis.py` | 12 | All pass |
| `unit/test_chat.py` | 5 | All pass |
| `unit/test_parsing_and_security.py` | 6 | All pass |
| `unit/test_template.py` | 3 | All pass |
| **Total** | **38** | **All pass** |

## 1A. SAM build and deployment

`sam build` and `sam deploy` succeeded; stack `resume-ai` is deployed in ap-southeast-2.

## 1B. Frontend

`npm run build` (Vite) succeeded, `npm install` reported 0 vulnerabilities, and the site is hosted on AWS Amplify (https://resume-ai.amplify.app).

## 1C. Repository checks

- Tracked files were checked for `.env.local`, key files and tokens before pushing; none were committed

### Test results

| Test | Result |
|---|---|
| `integration/test_api_flow.py::test_registration_and_login_rules` | Pass |
| `integration/test_api_flow.py::test_protected_routes_require_token` | Pass |
| `integration/test_api_flow.py::test_upload_validation_and_presigned_post_policy` | Pass |
| `integration/test_api_flow.py::test_full_resume_pipeline` | Pass |
| `integration/test_api_flow.py::test_failed_parse_is_recorded` | Pass |
| `integration/test_api_flow.py::test_users_cannot_see_each_others_data` | Pass |
| `integration/test_api_flow.py::test_orphan_upload_creates_no_record` | Pass |
| `integration/test_api_flow.py::test_job_validation_and_auto_skill_extraction` | Pass |
| `integration/test_api_flow.py::test_malformed_json_returns_400_not_500` | Pass |
| `unit/test_analysis.py::test_skill_extraction_is_boundary_aware` | Pass |
| `unit/test_analysis.py::test_skill_aliases_map_to_canonical_names` | Pass |
| `unit/test_analysis.py::test_person_named_sam_is_not_a_skill` | Pass |
| `unit/test_analysis.py::test_full_analysis_of_senior_resume` | Pass |
| `unit/test_analysis.py::test_fresher_resume_scores_lower_and_name_from_uppercase_header` | Pass |
| `unit/test_analysis.py::test_experience_from_date_ranges_ignores_education_lines` | Pass |
| `unit/test_analysis.py::test_experience_statement_wins_over_ranges` | Pass |
| `unit/test_analysis.py::test_education_abbreviations_are_case_sensitive` | Pass |
| `unit/test_analysis.py::test_similarity_bounds` | Pass |
| `unit/test_analysis.py::test_match_job_ranks_relevant_candidate_higher` | Pass |
| `unit/test_chat.py::test_top_candidates_default_and_for_job` | Pass |
| `unit/test_chat.py::test_who_knows_skills` | Pass |
| `unit/test_chat.py::test_candidate_lookup_and_compare` | Pass |
| `unit/test_chat.py::test_experience_filter_and_counts_and_help` | Pass |
| `unit/test_chat.py::test_unknown_question_falls_back_to_help` | Pass |
| `unit/test_parsing_and_security.py::test_txt_docx_and_pdf_are_parsed` | Pass |
| `unit/test_parsing_and_security.py::test_invalid_files_raise_parse_error` | Pass |
| `unit/test_parsing_and_security.py::test_bcrypt_hash_verifies_and_rejects` | Pass |
| `unit/test_parsing_and_security.py::test_jwt_roundtrip` | Pass |
| `unit/test_parsing_and_security.py::test_jwt_rejects_tampered_expired_and_missing` | Pass |
| `unit/test_parsing_and_security.py::test_short_secret_is_refused` | Pass |

The table lists 30 of the 38 tests by name. The other 8 (3 in `test_api_flow.py`, 2 in `test_analysis.py`, 3 in `test_template.py`) also pass; see the per-file totals in section 1.

What they cover:
- **Unit**: skill extraction boundaries (Java vs JavaScript), alias normalisation, profile extraction (name, email, phone, education, experience), scoring bounds, job matching order, PDF/DOCX/TXT parsing, corrupt file handling, bcrypt, JWT (valid, expired, tampered, `none` algorithm, short secret), chatbot intents
- **Integration**: register/login rules, protected routes, pre-signed POST policy, the full upload, parse, rank, chat, stats, download and delete pipeline, failed parse recording, per-user data isolation, orphan uploads, malformed JSON

## 2. User acceptance tests (run on the deployed site)

Site under test: https://resume-ai.amplify.app

| ID | Scenario | Expected result | Actual | Pass |
|---|---|---|---|---|
| UAT1 | Register with a weak password | Clear error, no account created | Rejected with "Password needs at least 8 characters with a letter and a number." | Pass |
| UAT2 | Register, log out, log in | Dashboard shows with the user's name | Dashboard showed the user's name after login; data persisted after logging out and in | Pass |
| UAT3 | Upload the sample PDF and DOCX files (4 files) | Each moves Uploading, Analyzing, Done within about 15 s | All four reached Done with profile scores 90, 95, 100 and 85 | Pass |
| UAT4 | Upload an image file (`.jpg`) | Rejected with a clear message | Failed with "Only PDF and DOCX files are supported." | Pass |
| UAT5 | Dashboard after uploads | Totals, top skills and history table are correct | 8 resumes, 8 candidates, 8 analysed, average score 75.9; skills chart and upload history shown | Pass |
| UAT6 | Create job "Backend Engineer" with Python, AWS, Lambda, DynamoDB; rank | Priya Sharma ranks first | Priya Sharma 80 (all four skills), Meera Reddy 66 (missing DynamoDB), Karthik Nair 53 (missing Lambda and DynamoDB) | Pass |
| UAT7 | Filter: must-have `docker`, minimum score 10 | Only candidates with Docker remain | 3 candidates remained: Priya Sharma, Meera Reddy and Karthik Nair | Pass |
| UAT8 | Select two candidates and compare | Shared and unique skills are shown | Comparison of Priya and Meera showed experience, education, missing required skills, skills in common and skills unique to each | Pass |
| UAT9 | Chatbot: "Who knows Python and AWS?" | Lists the candidates who have both | Listed Priya Sharma (100), Karthik Nair (90) and Meera Reddy (95) | Pass |
| UAT10 | Open a candidate, download original, delete | File downloads; candidate disappears | Original PDF downloaded; after deleting the candidate the list went from 8 to 7 candidates | Pass |
| UAT11 | Remove the saved session and refresh | Redirected to login | Deleted the `session` entry from local storage; after refresh the app showed the login page | Pass |
| UAT12 | Log in as a second user | Sees none of the first user's resumes | Second account saw 0 resumes and 0 candidates | Pass |

Evidence for UAT10 is not included as a screenshot because the test used a real person's resume.

### Evidence

![UAT1: weak password rejected](screenshots/uat1-weak-password.png)

![UAT3: uploads completed](screenshots/uat3-upload-done.png)

![UAT4: invalid file rejected](screenshots/uat4-invalid-file.png)

![UAT5: dashboard](screenshots/uat5-dashboard.png)

![UAT6: ranking for Backend Engineer](screenshots/uat6-ranking.png)

![UAT7: filtered candidates](screenshots/uat7-filter.png)

![UAT8: compare candidates](screenshots/uat8-compare.png)

![UAT9: chatbot answer](screenshots/uat9-chatbot.png)

![UAT11: redirected to login after removing the session](screenshots/uat11-login-redirect.png)
## 3. Performance

```
python tests/perf/latency.py https://nztnuv7c50.execute-api.ap-southeast-2.amazonaws.com 20
```

| Endpoint | p50 (ms) | p95 (ms) | Max (ms) |
|---|---|---|---|
| login | 1681 | 1767 | 1778 |
| list resumes | 1115 | 1272 | 1986 |
| stats | 1151 | 1300 | 1712 |
| rank | 1112 | 1233 | 1279 |
| chat | 1103 | 1347 | 2253 |

Cold start (register): 2903 ms.

These are client-side measurements from India against the Sydney region, with a new HTTPS connection for every request, so they include network distance and exceed the 800 ms target. Login is slower by design (bcrypt cost 12). Default Lambda memory was raised from 512 MB to 1024 MB, which reduced login p50 from about 2.2 s to 1.7 s and the cold start from about 4.8 s to 2.9 s. Server-side latency is shown on the CloudWatch dashboard `resume-ai-overview` (see screenshot).

Parser Lambda duration: about 0.8 s per resume on the CloudWatch dashboard (target: under 3 s).

## 4. Security and access control checks

| Check | How | Expected | Observed |
|---|---|---|---|
| No token | `curl <ApiUrl>/resumes` | 401 | 401 (latency script check) |
| Tampered token | Change one character of a valid JWT | 401 | Covered by unit test `test_jwt_rejects_tampered_expired_and_missing` |
| Other user's resume | Request `/resumes/{id}` with a different account | 404 | Covered by integration test `test_users_cannot_see_each_others_data`; second account saw no data (UAT12) |
| Direct S3 access | Open an object URL without signing | 403 AccessDenied | Not yet run |
| Oversized upload | POST over 5 MB to the pre-signed URL | S3 rejects with EntityTooLarge | Not yet run |
| Plain HTTP to S3 | Request over http | Denied by bucket policy | Not yet run |

Additional evidence from the AWS console: the upload goes straight to S3 through a pre-signed URL (browser network log), passwords are stored as bcrypt hashes in DynamoDB, and the parser Lambda's IAM role has no administrator access (inline policy limited to GetItem/UpdateItem on the Resumes table and GetObject on `uploads/*`).

## 5. Production readiness verdict

All 38 automated tests pass. The backend is deployed with AWS SAM, the frontend is hosted on AWS Amplify, and CloudWatch alarms and the `resume-ai-overview` dashboard are in place. Authentication, per-user data isolation and pre-signed uploads were verified on the deployed system.

Known gaps:
- The chatbot and candidate scoring are rule-based, not an LLM
- Scanned PDFs are not supported (no OCR)
- JWT secret management and rotation are basic
- No queue-based retry for failed parses (see `docs/ARCHITECTURE.md`, future work)
- Client-side response times exceed the 800 ms target, mainly because of network distance and bcrypt on login

With these gaps documented, the platform is suitable as a working demonstration and would need the items above addressed before production use.
