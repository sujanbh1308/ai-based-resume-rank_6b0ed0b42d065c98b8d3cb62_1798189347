"""Rule-based recruiter assistant. Answers questions about the user's analysed resumes.

Pure functions (no AWS calls) so the logic is easy to test. A Bedrock/LLM call could replace
`answer` later without changing the API contract.
"""
import re
from collections import Counter

from .analysis import extract_skills, match_job

HELP = (
    "I can answer questions about your analysed resumes. Try:\n"
    "• Top 3 candidates\n"
    "• Top 5 candidates for Backend Engineer\n"
    "• Who knows Python and AWS?\n"
    "• Candidates with 3+ years of experience\n"
    "• Tell me about Priya\n"
    "• Compare Priya and Rahul\n"
    "• What are the most common skills?\n"
    "• How many resumes have been uploaded?"
)


def _card(r, score=None):
    return {"resumeId": r["resumeId"], "name": r.get("name", "Unknown"),
            "score": float(score if score is not None else r.get("score", 0))}


def _find_by_name(low, resumes):
    words = set(re.findall(r"[a-z]+", low))
    hits = []
    for r in resumes:
        tokens = [t for t in re.findall(r"[a-z]+", str(r.get("name", "")).lower()) if len(t) >= 3]
        if tokens and any(t in words for t in tokens):
            hits.append(r)
    return hits


def _summary(r):
    skills = ", ".join(r.get("skills", [])[:12]) or "none detected"
    return (f"{r.get('name')} - {r.get('level', 'n/a')}, {float(r.get('experienceYears', 0)):g} yrs experience, "
            f"{r.get('education', 'education not stated')}.\nProfile score: {float(r.get('score', 0)):g}/100.\n"
            f"Skills: {skills}.")


def answer(message, resumes, jobs):
    low = message.lower().strip()
    ready = [r for r in resumes if r.get("status") == "PROCESSED"]

    if re.match(r"^(hi|hello|hey)\b", low) or re.search(r"\bhelp\b|what can you do", low):
        return {"reply": HELP, "candidates": []}

    if re.search(r"how many|number of|\bcount\b", low):
        failed = sum(1 for r in resumes if r.get("status") == "FAILED")
        pending = sum(1 for r in resumes if r.get("status") == "PENDING")
        return {"reply": f"You have {len(resumes)} resumes: {len(ready)} analysed, {pending} processing, "
                         f"{failed} failed.", "candidates": []}

    if not ready:
        return {"reply": "There are no analysed resumes yet. Upload some on the Upload page and ask me again.",
                "candidates": []}

    names = _find_by_name(low, ready)

    if re.search(r"\bcompare\b|\bvs\.?\b|\bversus\b", low) and len(names) >= 2:
        a, b = names[0], names[1]
        sa, sb = set(a.get("skills", [])), set(b.get("skills", []))
        reply = (f"{a['name']} vs {b['name']}\n"
                 f"• Score: {float(a.get('score', 0)):g} vs {float(b.get('score', 0)):g}\n"
                 f"• Experience: {float(a.get('experienceYears', 0)):g} vs {float(b.get('experienceYears', 0)):g} yrs\n"
                 f"• Shared skills: {', '.join(sorted(sa & sb)) or 'none'}\n"
                 f"• Only {a['name']}: {', '.join(sorted(sa - sb)) or 'none'}\n"
                 f"• Only {b['name']}: {', '.join(sorted(sb - sa)) or 'none'}")
        return {"reply": reply, "candidates": [_card(a), _card(b)]}

    if re.search(r"(common|popular|top|most).{0,20}skills?", low) and not names:
        counts = Counter(s for r in ready for s in r.get("skills", []))
        if not counts:
            return {"reply": "No skills were detected in the analysed resumes.", "candidates": []}
        lines = [f"• {skill}: {n} candidate{'s' if n != 1 else ''}" for skill, n in counts.most_common(8)]
        return {"reply": "Most common skills:\n" + "\n".join(lines), "candidates": []}

    if re.search(r"\b(top|best|rank|strongest)\b", low) and not names:
        n = int(m.group(1)) if (m := re.search(r"(?:top|best)\s*(\d{1,2})", low)) else 3
        job = next((j for j in jobs if j.get("title", "").lower() in low), None)
        if job:
            results = [(r, match_job(r, job)) for r in ready]
            scored = [(r, res["matchScore"]) for r, res in results]
            why = {r["resumeId"]: "Matched: " + (", ".join(res["matched"]) or "none")
                   + ". Missing: " + (", ".join(res["missing"]) or "none") + "."
                   for r, res in results}
            header = f"Top {min(n, len(scored))} for {job['title']}:"
        else:
            scored = [(r, float(r.get("score", 0))) for r in ready]
            why = {r["resumeId"]: "Skills: " + (", ".join(r.get("skills", [])[:6]) or "none detected") + "."
                   for r in ready}
            header = f"Top {min(n, len(scored))} by profile score:"
        scored.sort(key=lambda t: -t[1])
        top = scored[:n]
        lines = [f"{i}. {r['name']} - {s:g}\n   {why[r['resumeId']]}" for i, (r, s) in enumerate(top, 1)]
        return {"reply": header + "\n" + "\n".join(lines), "candidates": [_card(r, s) for r, s in top]}
    if names:
        r = names[0]
        return {"reply": _summary(r) + ("\n" + "\n".join("• " + i for i in r.get("insights", [])[:4])
                                         if r.get("insights") else ""), "candidates": [_card(r)]}

    skills = extract_skills(message)
    if skills:
        everyone = [r for r in ready if all(s in r.get("skills", []) for s in skills)]
        label = " and ".join(skills)
        if not everyone:
            partial = [r for r in ready if any(s in r.get("skills", []) for s in skills)]
            if partial:
                lines = [f"• {r['name']} ({', '.join(s for s in skills if s in r.get('skills', []))})"
                         for r in partial[:8]]
                return {"reply": f"Nobody has all of {label}. Closest matches:\n" + "\n".join(lines),
                        "candidates": [_card(r) for r in partial[:8]]}
            return {"reply": f"No analysed resume mentions {label}.", "candidates": []}
        lines = [f"• {r['name']} - {float(r.get('score', 0)):g}" for r in everyone[:10]]
        return {"reply": f"{len(everyone)} candidate{'s' if len(everyone) != 1 else ''} with {label}:\n"
                         + "\n".join(lines), "candidates": [_card(r) for r in everyone[:10]]}

    if m := re.search(r"(\d+(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)", low):
        years = float(m.group(1))
        hits = [r for r in ready if float(r.get("experienceYears", 0)) >= years]
        hits.sort(key=lambda r: -float(r.get("experienceYears", 0)))
        if not hits:
            return {"reply": f"No candidates have {years:g}+ years of experience.", "candidates": []}
        lines = [f"• {r['name']} - {float(r.get('experienceYears', 0)):g} yrs" for r in hits[:10]]
        return {"reply": f"{len(hits)} candidate{'s' if len(hits) != 1 else ''} with {years:g}+ years:\n"
                         + "\n".join(lines), "candidates": [_card(r) for r in hits[:10]]}

    return {"reply": "I did not catch that.\n\n" + HELP, "candidates": []}
