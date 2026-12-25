from common.analysis import (analyze, extract_certifications, extract_education, extract_experience_years,
                             extract_projects, extract_skills, match_job, normalize_skills, similarity)
import json
from unittest.mock import patch
from sample_data import RESUMES


def test_skill_extraction_is_boundary_aware():
    skills = extract_skills("Expert in JavaScript and Node.js. Used C++ and C# daily.")
    assert "JavaScript" in skills and "Node.js" in skills and "C++" in skills and "C#" in skills
    assert "Java" not in skills  # must not match inside JavaScript


def test_skill_aliases_map_to_canonical_names():
    assert normalize_skills(["reactjs", "postgres", "K8s", "Rust ", "rust"]) == ["React", "PostgreSQL", "Kubernetes", "Rust"]


def test_person_named_sam_is_not_a_skill():
    assert "AWS SAM" not in extract_skills("Sam Wilson, software engineer")


def test_full_analysis_of_senior_resume():
    r = analyze(RESUMES["priya_sharma"])
    assert r["name"] == "Priya Sharma"
    assert r["email"] == "priya.sharma@example.com"
    assert r["phone"].startswith("+91")
    assert r["education"] == "Master's"
    assert r["experienceYears"] == 7
    assert r["level"] == "Senior"
    assert {"Python", "AWS", "DynamoDB", "Lambda"} <= set(r["skills"])
    assert r["score"] > 80
    assert any("Strong in Cloud" in i for i in r["insights"])
    assert r["analysisSource"] == "deterministic-fallback"
    assert r["strengths"] and r["weaknesses"] is not None


def test_fresher_resume_scores_lower_and_name_from_uppercase_header():
    fresher, senior = analyze(RESUMES["ananya_iyer"]), analyze(RESUMES["priya_sharma"])
    assert fresher["name"] == "Ananya Iyer"
    assert fresher["level"] == "Fresher"
    assert fresher["education"] == "Bachelor's"
    assert fresher["score"] < senior["score"]


def test_experience_from_date_ranges_ignores_education_lines():
    text = "Developer, Acme (2020 - 2023)\nB.Tech, Some University (2016 - 2020)"
    assert extract_experience_years(text, now_year=2026) == 3


def test_experience_statement_wins_over_ranges():
    assert extract_experience_years("5+ years of professional experience. Acme (2020 - 2021)") == 5


def test_education_abbreviations_are_case_sensitive():
    assert extract_education("Please contact me about MS Excel")[1] == "Not stated"
    assert extract_education("B.E. in Computer Science")[1] == "Bachelor's"


def test_similarity_bounds():
    assert similarity("python aws lambda", "python aws lambda") > 0.99
    assert similarity("python aws", "carpentry plumbing") == 0.0
    assert similarity("", "anything") == 0.0


def test_certification_and_project_extraction():
    text = """Alex Singh
Certifications
AWS Certified Solutions Architect - Professional
CISSP
Projects
Serverless Resume Ranker - Python and AWS
Smart Inventory Dashboard
Education
B.Tech"""
    assert extract_certifications(text) == ["AWS Certified Solutions Architect - Professional", "CISSP"]
    assert extract_projects(text) == ["Serverless Resume Ranker", "Smart Inventory Dashboard"]


def test_match_job_ranks_relevant_candidate_higher():
    job = {"requiredSkills": ["Python", "AWS", "Lambda", "DynamoDB"], "minExperience": 3,
           "description": "Serverless backend engineer building AWS Lambda services in Python"}
    strong = dict(analyze(RESUMES["priya_sharma"]), rawText=RESUMES["priya_sharma"])
    weak = dict(analyze(RESUMES["rahul_verma"]), rawText=RESUMES["rahul_verma"])
    a, b = match_job(strong, job), match_job(weak, job)
    assert a["matchScore"] > b["matchScore"]
    assert a["missing"] == [] and "Python" in b["missing"]
    assert 0 <= b["matchScore"] <= 100


def test_gemini_success_and_fallback(monkeypatch):
    text = RESUMES["priya_sharma"]
    monkeypatch.setenv("GEMINI_API_KEY", "")
    assert analyze(text)["analysisSource"] == "deterministic-fallback"

    response = json.dumps({
        "candidates": [{"content": {"parts": [{"text": json.dumps({
            "strengths": ["Strong cloud experience"],
            "weaknesses": ["No Kubernetes evidence"],
            "missingSkills": ["Kubernetes"],
            "improvementSuggestions": ["Add container orchestration experience"],
        })}]}}]
    }).encode("utf-8")

    class FakeResponse:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return response

    monkeypatch.setenv("GEMINI_API_KEY", "configured-test-key")
    with patch("urllib.request.urlopen", return_value=FakeResponse()):
        result = analyze(text)
    assert result["analysisSource"] == "gemini"
    assert "Kubernetes" in result["missingSkills"]
