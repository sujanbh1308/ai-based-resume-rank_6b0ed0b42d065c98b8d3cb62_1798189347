"""Resume analysis: skill extraction, candidate profile, scoring and job matching.

Everything here is pure Python (no AWS calls) so it is fast to unit-test.
"""
import math
import re
import json
import os
import urllib.request
from collections import Counter
from datetime import datetime, timezone

# Canonical skill first, then aliases, separated by "|". Matching is case-insensitive
# and boundary-aware so "Java" does not match "JavaScript".
TAXONOMY = {
    "Languages": [
        "Python", "Java", "JavaScript|js|ecmascript", "TypeScript", "C++|cpp", "C#|csharp",
        "Go|golang", "Rust", "Kotlin", "Swift", "PHP", "Ruby", "Scala", "SQL", "Bash|shell scripting", "MATLAB",
    ],
    "Frontend": [
        "React|react.js|reactjs", "Angular|angularjs", "Vue|vue.js|vuejs", "Next.js|nextjs", "HTML|html5",
        "CSS|css3", "Tailwind CSS|tailwind|tailwindcss", "Bootstrap", "Redux", "jQuery", "Vite",
    ],
    "Backend": [
        "Node.js|nodejs|node js", "Express.js|expressjs|express js", "Flask", "Django", "FastAPI",
        "Spring Boot|springboot|spring framework", "REST APIs|rest api|restful|restful apis", "GraphQL",
        "Microservices|microservice", ".NET|dotnet|asp.net",
    ],
    "Databases": [
        "MySQL", "PostgreSQL|postgres", "MongoDB|mongo", "DynamoDB", "Redis", "SQLite", "Oracle",
        "Cassandra", "Firebase", "NoSQL", "Elasticsearch",
    ],
    "Cloud": [
        "AWS|amazon web services", "EC2", "S3|amazon s3", "Lambda|aws lambda", "API Gateway", "CloudFormation",
        "CloudWatch", "IAM", "AWS SAM|serverless application model", "Azure", "GCP|google cloud",
        "Serverless", "ECS", "EKS", "RDS", "SNS", "SQS", "Cloud Computing|cloud computing",
    ],
    "DevOps": [
        "Docker", "Kubernetes|k8s", "Terraform", "Jenkins", "Git", "GitHub", "GitLab",
        "CI/CD|cicd|ci cd", "GitHub Actions", "Linux", "Ansible", "Nginx",
    ],
    "Data & AI": [
        "Machine Learning|ml", "Deep Learning", "NLP|natural language processing", "TensorFlow", "PyTorch",
        "Scikit-learn|sklearn", "Pandas", "NumPy", "OpenCV", "Data Analysis", "Power BI", "Tableau",
        "Excel|ms excel|microsoft excel|advanced excel", "Apache Spark|pyspark", "Hadoop", "Kafka",
        "LLM|large language models", "Generative AI|genai",
    ],
    "Security": [
        "Cybersecurity|cyber security|information security", "Penetration Testing|pentesting|pen testing",
        "OWASP", "Wireshark", "Burp Suite", "Nmap", "Metasploit", "Cryptography", "SIEM", "Network Security",
    ],
    "Practices": [
        "Agile", "Scrum", "Jira", "Unit Testing|pytest|junit|jest", "Leadership", "Communication",
        "Problem Solving", "Teamwork|team player", "Project Management",
    ],
}

_ALIAS_TO_CANONICAL = {}
_SKILL_CATEGORY = {}
_PATTERNS = []
for _category, _entries in TAXONOMY.items():
    for _entry in _entries:
        _names = _entry.split("|")
        _canonical = _names[0]
        _SKILL_CATEGORY[_canonical] = _category
        for _n in _names:
            _ALIAS_TO_CANONICAL[_n.lower()] = _canonical
        _alts = "|".join(re.escape(n) for n in sorted(_names, key=len, reverse=True))
        _PATTERNS.append((_canonical, re.compile(rf"(?<![A-Za-z0-9+#.]){_alts}(?![A-Za-z0-9+#])", re.I)))

CATEGORY_ORDER = list(TAXONOMY)


def extract_skills(text):
    found = [skill for skill, rx in _PATTERNS if rx.search(text)]
    return found


def normalize_skill(raw):
    raw = str(raw).strip()
    return _ALIAS_TO_CANONICAL.get(raw.lower(), raw)


def normalize_skills(values):
    seen, out = set(), []
    for v in values:
        s = normalize_skill(v)
        if s and s.lower() not in seen:
            seen.add(s.lower())
            out.append(s)
    return out


# --------------------------------------------------------------------------- profile

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"\+?\d[\d\s().-]{8,18}\d")
_NOT_NAMES = {"resume", "curriculum", "vitae", "cv", "profile", "summary", "objective", "contact",
              "education", "experience", "skills", "address", "email", "phone", "mobile"}


def extract_email(text):
    m = EMAIL_RE.search(text)
    return m.group(0).lower() if m else ""


def extract_phone(text):
    for m in PHONE_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if 10 <= len(digits) <= 13:
            return m.group(0).strip()
    return ""


def extract_name(text, email=""):
    for line in [ln.strip() for ln in text.splitlines() if ln.strip()][:6]:
        if re.fullmatch(r"[A-Za-z][A-Za-z.'\- ]{1,40}", line):
            words = line.split()
            if 1 <= len(words) <= 4 and not any(w.lower().strip(".") in _NOT_NAMES for w in words):
                return " ".join(w.capitalize() if w.isupper() else w for w in words)
    if email:
        local = re.split(r"[._\-+0-9]+", email.split("@")[0])
        parts = [p.capitalize() for p in local if len(p) > 1]
        if parts:
            return " ".join(parts[:3])
    return "Unknown candidate"


_EDU_LONG = [
    (4, "PhD", re.compile(r"\b(?:ph\.?d|doctorate|doctoral)\b", re.I)),
    (3, "Master's", re.compile(r"\b(?:master'?s?|post[- ]?graduate)\b", re.I)),
    (2, "Bachelor's", re.compile(r"\bbachelor'?s?\b", re.I)),
    (1, "Diploma", re.compile(r"\bdiploma\b", re.I)),
]
_EDU_ABBR = [  # case-sensitive on purpose: "ME" / "MS" are ordinary words otherwise
    (3, "Master's", re.compile(r"(?<![A-Za-z])(?:M\.?Tech|M\.E\.?|M\.?Sc|M\.S\.|MBA|MCA)(?![A-Za-z])")),
    (2, "Bachelor's", re.compile(r"(?<![A-Za-z])(?:B\.?Tech|B\.E\.?|BE|B\.?Sc|B\.S\.|BCA|B\.?Com|BBA)(?![A-Za-z])")),
]


def extract_education(text):
    best = (0, "Not stated")
    for level, label, rx in _EDU_LONG + _EDU_ABBR:
        if level > best[0] and rx.search(text):
            best = (level, label)
    return best


_EXP_A = re.compile(r"(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?(?:\s+[A-Za-z]+){0,3}\s+experience", re.I)
_EXP_B = re.compile(r"experience\s*(?:of|:|-)?\s*(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)", re.I)
_RANGE = re.compile(r"((?:19|20)\d{2})\s*(?:-|–|—|to)\s*((?:19|20)\d{2}|present|current|now|till date|ongoing)", re.I)
_EDU_LINE = re.compile(r"b\.?tech|b\.?e\b|bachelor|master|m\.?tech|university|college|school|institute|cgpa|gpa|"
                       r"percentage|diploma|degree|hsc|ssc|class (?:x|xii)", re.I)


def extract_experience_years(text, now_year=None):
    now_year = now_year or datetime.now(timezone.utc).year
    stated = [float(m.group(1)) for rx in (_EXP_A, _EXP_B) for m in rx.finditer(text)]
    stated = [y for y in stated if y <= 40]
    if stated:
        return round(max(stated), 1)
    spans = []
    for line in text.splitlines():
        if _EDU_LINE.search(line):
            continue
        for m in _RANGE.finditer(line):
            start = int(m.group(1))
            end = int(m.group(2)) if m.group(2).isdigit() else now_year
            if 1980 <= start <= end <= now_year + 1:
                spans.append((start, end))
    total, cursor = 0, None
    for start, end in sorted(spans):
        if cursor is None or start > cursor[1]:
            if cursor:
                total += cursor[1] - cursor[0]
            cursor = [start, end]
        else:
            cursor[1] = max(cursor[1], end)
    if cursor:
        total += cursor[1] - cursor[0]
    return float(min(total, 40))


def level_label(years):
    if years < 1:
        return "Fresher"
    if years < 3:
        return "Junior"
    if years < 6:
        return "Mid-level"
    return "Senior"


def skills_by_category(skills):
    out = {}
    for s in skills:
        out.setdefault(_SKILL_CATEGORY.get(s, "Other"), []).append(s)
    return out


def build_insights(skills, years, edu_label, text):
    insights = [f"{level_label(years)} profile"
                + (f" with about {years:g} years of experience" if years else " with no stated work experience")]
    groups = sorted(skills_by_category(skills).items(), key=lambda kv: -len(kv[1]))
    for category, items in groups[:2]:
        if len(items) >= 2:
            insights.append(f"Strong in {category}: {', '.join(items[:4])}")
    if len(skills) < 5:
        insights.append("Few recognisable skills were found; the resume may be sparse")
    if re.search(r"certif", text, re.I):
        insights.append("Lists certifications")
    if re.search(r"github\.com|linkedin\.com", text, re.I):
        insights.append("Links to an online profile (GitHub or LinkedIn)")
    if re.search(r"\bprojects?\b", text, re.I):
        insights.append("Describes hands-on projects")
    if re.search(r"\d+\s*%|\$\s*\d+|\d+\s*(?:users|customers|requests|clients)", text, re.I):
        insights.append("Includes measurable results")
    if edu_label == "Not stated":
        insights.append("No degree was detected")
    return insights


def extract_certifications(text):
    certifications = []
    lines = [line.strip(" \t-*") for line in text.splitlines() if line.strip()]
    section = False
    for line in lines:
        if re.match(r"^(?:certifications?|licenses?|credentials?)\s*:?\s*$", line, re.I):
            section = True
            continue
        if section:
            if re.match(r"^[A-Z][A-Za-z ]{2,30}:?$", line):
                if re.search(r"\b(?:education|experience|projects|skills|summary)\b", line, re.I):
                    break
            for match in re.finditer(
                r"\b(?:AWS Certified [A-Za-z0-9 &.-]+|Microsoft Certified [A-Za-z0-9 &.-]+"
                r"|Google Cloud [A-Za-z0-9 &.-]+|Scrum (?:Master|Product Owner)|"
                r"PMP|CISM|CISSP|CompTIA [A-Za-z0-9 +.-]+)\b",
                line,
                re.I,
            ):
                value = re.sub(r"\s+", " ", match.group(0)).strip(" .")
                if value.lower() not in {v.lower() for v in certifications}:
                    certifications.append(value)
    return certifications[:20]


def extract_projects(text):
    projects = []
    section = False
    for line in text.splitlines():
        line = line.strip(" \t-*")
        if not line:
            continue
        if re.match(r"^projects?\s*:?\s*$", line, re.I):
            section = True
            continue
        if section and re.match(r"^(?:education|experience|certifications?|skills|summary)\b", line, re.I):
            break
        if section:
            title = re.split(r"\s*[|:-]\s*", line, maxsplit=1)[0].strip()
            if 2 <= len(title) <= 100:
                projects.append(title)
    return list(dict.fromkeys(projects))[:20]


def general_score(skills, years, edu_level, has_email, has_phone):
    """0-100 profile strength when no job is selected: skills 50, experience 25, education 15, contact 10."""
    score = min(len(skills) / 12, 1) * 50 + min(years / 5, 1) * 25 + min(edu_level, 3) / 3 * 15
    score += 5 * bool(has_email) + 5 * bool(has_phone)
    return round(score, 1)


def analyze(text):
    email = extract_email(text)
    phone = extract_phone(text)
    skills = extract_skills(text)
    years = extract_experience_years(text)
    edu_level, edu_label = extract_education(text)
    result = {
        "name": extract_name(text, email),
        "email": email,
        "phone": phone,
        "education": edu_label,
        "experienceYears": years,
        "level": level_label(years),
        "skills": skills,
        "certifications": extract_certifications(text),
        "projects": extract_projects(text),
        "insights": build_insights(skills, years, edu_label, text),
        "score": general_score(skills, years, edu_level, email, phone),
        "strengths": [],
        "weaknesses": [],
        "improvementSuggestions": [],
        "missingSkills": [],
        "analysisSource": "deterministic-fallback",
    }
    result["strengths"] = result["insights"][:3]
    if len(skills) < 5:
        result["weaknesses"].append("A limited set of recognised technical skills was detected")
    if edu_label == "Not stated":
        result["weaknesses"].append("Education is not clearly stated")
    if not result["phone"]:
        result["weaknesses"].append("Phone number is not clearly stated")
    result["improvementSuggestions"] = [
        "Add measurable project outcomes and technologies used",
        "Use clear section headings for skills, experience, education and certifications",
    ]
    return _apply_gemini(result, text)


def _apply_gemini(result, text):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return result
    model = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash").strip()
    prompt = (
        "Analyse this resume and return only valid JSON with keys strengths, weaknesses, "
        "missingSkills, improvementSuggestions. Use short strings and do not infer protected "
        "traits or identity attributes. Resume:\n" + text[:12000]
    )
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    request = urllib.request.Request(url, data=payload, method="POST",
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            body = json.loads(response.read().decode("utf-8"))
        content = body["candidates"][0]["content"]["parts"][0]["text"]
        content = content.strip()
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\s*", "", content)
            content = re.sub(r"\s*```$", "", content)
        ai = json.loads(content)
        if not isinstance(ai, dict):
            raise ValueError("Gemini response was not a JSON object")
        for field in ("strengths", "weaknesses", "missingSkills", "improvementSuggestions"):
            value = ai.get(field)
            if isinstance(value, list):
                result[field] = [str(v).strip()[:300] for v in value if str(v).strip()][:20]
        result["analysisSource"] = "gemini"
        result["analysisModel"] = model
    except Exception:
        result["analysisSource"] = "deterministic-fallback"
        result["analysisError"] = "Gemini unavailable; deterministic analysis used"
    return result


# --------------------------------------------------------------------------- job matching

_STOP = set("""a an the and or of to in for with on at by from as is are was were be been this that these those it its
you your we our their they he she i not no nor but if then than so such can will would should could may might must have
has had do does did using use used work working experience years year skills skill ability strong good knowledge etc
responsible role job candidate candidates team company looking required requirements preferred""".split())


def _tokens(text):
    return [t for t in re.findall(r"[a-z][a-z0-9+#.]+", text.lower()) if t not in _STOP]


def similarity(a, b):
    """Cosine similarity between bag-of-words vectors (0-1)."""
    ca, cb = Counter(_tokens(a)), Counter(_tokens(b))
    if not ca or not cb:
        return 0.0
    dot = sum(ca[t] * cb[t] for t in ca.keys() & cb.keys())
    return dot / (math.sqrt(sum(v * v for v in ca.values())) * math.sqrt(sum(v * v for v in cb.values())))


def match_job(resume, job):
    """Score a processed resume (0-100) against a job: skills 55%, keywords 20%, experience 25%."""
    required = job.get("requiredSkills") or []
    have = {s.lower() for s in resume.get("skills", [])}
    matched = [s for s in required if s.lower() in have]
    missing = [s for s in required if s.lower() not in have]
    keyword = min(similarity(job.get("description", ""), resume.get("rawText", "")) * 2.5, 1.0)
    years = float(resume.get("experienceYears", 0))
    min_exp = float(job.get("minExperience", 0) or 0)
    exp_ratio = 1.0 if min_exp <= 0 else min(years / min_exp, 1.0)
    if required:
        score = 100 * (0.55 * len(matched) / len(required) + 0.20 * keyword + 0.25 * exp_ratio)
    else:
        score = 0.6 * keyword * 100 + 0.4 * float(resume.get("score", 0))
    return {"matchScore": round(score, 1), "matched": matched, "missing": missing,
            "keywordSimilarity": round(keyword, 2)}
