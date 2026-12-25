from common.analysis import analyze
from common.chat import answer
from sample_data import RESUMES


def _resumes():
    out = []
    for i, (k, text) in enumerate(RESUMES.items()):
        out.append(dict(analyze(text), resumeId=str(i), status="PROCESSED", rawText=text))
    return out


JOBS = [{"jobId": "j1", "title": "Backend Engineer", "requiredSkills": ["Python", "AWS"], "minExperience": 3,
         "description": "Python AWS serverless"}]


def test_top_candidates_default_and_for_job():
    r = answer("Top 2 candidates", _resumes(), JOBS)
    assert r["reply"].startswith("Top 2") and len(r["candidates"]) == 2
    r = answer("top 3 candidates for backend engineer", _resumes(), JOBS)
    assert "Backend Engineer" in r["reply"]


def test_who_knows_skills():
    r = answer("Who knows Python and AWS?", _resumes(), JOBS)
    names = {c["name"] for c in r["candidates"]}
    assert {"Priya Sharma", "Meera Reddy", "Karthik Nair"} <= names
    assert "Rahul Verma" not in names


def test_candidate_lookup_and_compare():
    assert "Priya Sharma" in answer("tell me about priya", _resumes(), JOBS)["reply"]
    r = answer("compare Priya and Rahul", _resumes(), JOBS)
    assert "Shared skills" in r["reply"] and len(r["candidates"]) == 2


def test_experience_filter_and_counts_and_help():
    assert "Priya Sharma" in answer("candidates with 5+ years", _resumes(), JOBS)["reply"]
    assert "5 resumes" in answer("how many resumes", _resumes(), JOBS)["reply"]
    assert "Try:" in answer("hello", [], [])["reply"]
    assert "no analysed resumes" in answer("top 3", [], [])["reply"]
    assert "Most common skills" in answer("what are the most common skills", _resumes(), JOBS)["reply"]


def test_unknown_question_falls_back_to_help():
    assert "did not catch" in answer("tell a joke please", _resumes(), JOBS)["reply"]
