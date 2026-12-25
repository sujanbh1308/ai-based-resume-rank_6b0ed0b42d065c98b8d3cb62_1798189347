# Fixes applied (deployment blockers)

1. **Every uploaded resume ended up FAILED on AWS.** `ParserFunction` reads the resume
   record (`GetItem`) before updating it, but its IAM policy only allowed `UpdateItem`.
   Added `dynamodb:GetItem` in `template.yaml`.
2. **Shortlist button failed on AWS.** `ResumesFunction` updates the `shortlisted` flag but
   had no `dynamodb:UpdateItem` permission. Added it.
3. **Shortlist blocked by the browser (CORS).** The route is `PUT /resumes/{id}/shortlist`,
   but the API's CORS config did not allow `PUT`. Added it.
4. **Deploy scripts continued after a failed deploy**, writing `VITE_API_URL=None` into the
   frontend build. `deploy.ps1` and `deploy.sh` now stop on the first failing command,
   verify AWS credentials first, verify stack outputs exist, and automatically delete a
   stack stuck in `ROLLBACK_COMPLETE` before redeploying. Removed the broken
   `frontend/.env.production`.
5. **Added `tests/unit/test_template.py`** so missing IAM permissions or CORS methods are
   caught by `pytest` (Moto does not enforce IAM, so the other tests could not catch them).

Verified: `pytest` 38/38 passing, `cfn-lint template.yaml` clean, `npm run build` succeeds.
