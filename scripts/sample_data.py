"""Sample resumes plus tiny PDF/DOCX writers, used by tests and by scripts/make_samples.py."""
import io
import zipfile
from xml.sax.saxutils import escape

RESUMES = {
    "priya_sharma": """Priya Sharma
priya.sharma@example.com | +91 98450 11223 | linkedin.com/in/priyasharma | github.com/priyasharma

Summary
Senior backend engineer with 7 years of experience building serverless systems on AWS.

Skills
Python, Java, SQL, AWS, Lambda, API Gateway, DynamoDB, S3, CloudWatch, IAM, CloudFormation, Docker, Kubernetes,
Terraform, CI/CD, GitHub Actions, REST APIs, Microservices, Agile, Leadership

Experience
Senior Software Engineer, Cloudline Technologies (2019 - Present)
- Designed a serverless order pipeline handling 2 million requests per day, cutting costs by 35%.
- Led a team of 6 engineers and mentored juniors.
Software Engineer, DataBridge (2016 - 2019)

Education
M.Tech in Computer Science, IISc Bangalore (2014 - 2016)

Certifications
AWS Certified Solutions Architect - Associate
Projects
Built an internal resume search tool with DynamoDB and Lambda.
""",
    "rahul_verma": """Rahul Verma
rahul.verma@example.com | 9876501234

Profile
Frontend developer with 3 years of experience crafting accessible interfaces.

Skills
JavaScript, TypeScript, React, Redux, HTML, CSS, Tailwind CSS, Vite, Node.js, Express.js, MongoDB, Git, REST APIs,
Unit Testing, Communication, Teamwork

Experience
Frontend Developer, PixelWorks (2022 - 2025)
- Improved page load time by 40% across 3 customer-facing apps.

Education
B.Tech in Information Science, RV College of Engineering (2018 - 2022)
Projects
Portfolio site and an e-commerce dashboard using React and Node.js.
""",
    "ananya_iyer": """ANANYA IYER
ananya.iyer@example.com
+91 90000 45678

Objective
Final year student looking for an entry level data role.

Skills
Python, Pandas, NumPy, Scikit-learn, Machine Learning, SQL, MySQL, Tableau, Excel, Git

Projects
Crop yield prediction using machine learning with Python and Scikit-learn.
Sales dashboard built in Tableau.

Education
B.E. in Computer Science, BMS College of Engineering, CGPA 8.9 (2021 - 2025)
""",
    "karthik_nair": """Karthik Nair
karthik.nair@example.com | +91 99887 66554 | github.com/karthiknair

Summary
Security analyst with 4 years of experience in vulnerability assessment and incident response.

Skills
Cybersecurity, Penetration Testing, OWASP, Burp Suite, Nmap, Metasploit, Wireshark, Network Security, SIEM,
Cryptography, Linux, Python, Bash, Docker, AWS, IAM

Experience
Security Analyst, SecureNet Labs (2021 - 2025)
- Found and fixed 120+ vulnerabilities across 15 client applications.

Education
B.Tech in Computer Science, NIT Surathkal (2017 - 2021)
Certifications
CEH, CompTIA Security+
""",
    "meera_reddy": """Meera Reddy
meera.reddy@example.com | +91 98765 43210

Summary
Full-stack developer with 5 years of experience in web applications and cloud deployments.

Skills
Python, JavaScript, React, Flask, Django, PostgreSQL, MySQL, AWS, EC2, S3, Lambda, Docker, Git, REST APIs, Agile, Jira

Experience
Full Stack Developer, Nimbus Apps (2020 - 2025)
- Migrated a monolith to AWS Lambda and API Gateway, reducing latency by 45%.

Education
B.E. in Computer Science, Bangalore Institute of Technology (2016 - 2020)
Projects
Built a hostel food waste tracker with Flask and SQLite.
""",
}


def make_docx(text):
    paragraphs = "".join(f"<w:p><w:r><w:t xml:space=\"preserve\">{escape(line)}</w:t></w:r></w:p>"
                         for line in text.splitlines())
    document = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                f"<w:body>{paragraphs}</w:body></w:document>")
    content_types = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                     '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                     '<Default Extension="xml" ContentType="application/xml"/>'
                     '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/document.xml", document)
    return buf.getvalue()


def make_pdf(text):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    for line in text.splitlines():
        if y < 50:
            c.showPage()
            y = 800
        c.setFont("Helvetica", 10)
        c.drawString(40, y, line[:110])
        y -= 14
    c.save()
    return buf.getvalue()
