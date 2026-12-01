"""Resume Intelligence - FastAPI backend (spaCy + PyMuPDF)."""
import re
from collections import Counter

import fitz  # PyMuPDF
import spacy
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from spacy.matcher import PhraseMatcher

app = FastAPI(title="Resume Intelligence API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

nlp = spacy.load("en_core_web_sm")

SKILLS = {
    "Languages": ["python", "java", "javascript", "typescript", "c", "c++", "c#", "go", "rust",
                  "php", "ruby", "kotlin", "swift", "r", "sql", "bash", "scala", "matlab"],
    "Web": ["react", "angular", "vue", "next.js", "node.js", "express", "django", "flask",
            "fastapi", "spring boot", "html", "css", "tailwind", "bootstrap", "rest api",
            "graphql", "redux"],
    "Data & AI": ["machine learning", "deep learning", "nlp", "computer vision", "pandas",
                  "numpy", "scikit-learn", "tensorflow", "pytorch", "keras", "spacy", "nltk",
                  "opencv", "data analysis", "data visualization", "power bi", "tableau",
                  "excel", "statistics", "llm", "transformers", "hugging face"],
    "Databases": ["mysql", "postgresql", "mongodb", "redis", "sqlite", "oracle", "firebase",
                  "elasticsearch", "cassandra"],
    "Cloud & DevOps": ["aws", "azure", "gcp", "docker", "kubernetes", "jenkins", "terraform",
                       "ci/cd", "linux", "git", "github", "gitlab", "ansible", "nginx"],
    "Practices": ["agile", "scrum", "microservices", "unit testing", "tdd", "oop",
                  "data structures", "algorithms", "system design", "jira"],
    "Soft skills": ["communication", "leadership", "teamwork", "problem solving",
                    "time management", "critical thinking"],
}
ALIASES = {"js": "javascript", "ts": "typescript", "reactjs": "react", "nodejs": "node.js",
           "node": "node.js", "postgres": "postgresql", "k8s": "kubernetes",
           "scikit learn": "scikit-learn", "sklearn": "scikit-learn", "ml": "machine learning",
           "dl": "deep learning", "natural language processing": "nlp",
           "amazon web services": "aws", "google cloud": "gcp", "mongo": "mongodb"}

CATEGORY_OF = {s: cat for cat, items in SKILLS.items() for s in items}

matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
for term in list(CATEGORY_OF) + list(ALIASES):
    matcher.add(term, [nlp.make_doc(term)])

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)\d{3,5}[\s-]?\d{3,5}")
EXP_RE = re.compile(r"(\d{1,2})\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:\w+\s+)?experience", re.I)
DEGREE_RE = re.compile(
    r"\b(b\.?\s?tech|m\.?\s?tech|b\.?\s?e\b|b\.?\s?sc|m\.?\s?sc|bca|mca|mba|ph\.?d|"
    r"bachelor(?:'s)?(?: of [A-Za-z ]+)?|master(?:'s)?(?: of [A-Za-z ]+)?)", re.I)


def read_file(upload: UploadFile, data: bytes) -> str:
    name = (upload.filename or "").lower()
    if name.endswith(".pdf"):
        with fitz.open(stream=data, filetype="pdf") as pdf:
            return "\n".join(page.get_text() for page in pdf)
    if name.endswith(".txt"):
        return data.decode("utf-8", errors="ignore")
    raise HTTPException(400, "Upload a PDF or TXT resume.")


def find_skills(text: str) -> set[str]:
    doc = nlp(text)
    found = set()
    for match_id, _, _ in matcher(doc):
        term = nlp.vocab.strings[match_id]
        found.add(ALIASES.get(term, term))
    return found


def keywords(text: str) -> list[str]:
    doc = nlp(text)
    return [t.lemma_.lower() for t in doc
            if t.pos_ in {"NOUN", "PROPN"} and t.is_alpha and not t.is_stop and len(t) > 2]


def extract_info(text: str) -> dict:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    name = None
    head = nlp(" ".join(lines[:5]))
    for ent in head.ents:
        if ent.label_ == "PERSON":
            name = ent.text
            break
    if not name and lines and 1 < len(lines[0].split()) <= 4 and lines[0].replace(" ", "").isalpha():
        name = lines[0]

    email = EMAIL_RE.search(text)
    phone = next((p.group().strip() for p in PHONE_RE.finditer(text)
                  if len(re.sub(r"\D", "", p.group())) >= 10), None)
    exp = [int(x) for x in EXP_RE.findall(text)]
    degrees = sorted({m.group().strip() for m in DEGREE_RE.finditer(text)})
    orgs = [e.text for e in nlp(text[:3000]).ents if e.label_ == "ORG"]
    skills = sorted(find_skills(text))
    return {
        "name": name,
        "email": email.group() if email else None,
        "phone": phone,
        "experience_years": max(exp) if exp else None,
        "education": degrees[:4],
        "organizations": list(dict.fromkeys(orgs))[:6],
        "skills": [{"name": s, "category": CATEGORY_OF.get(s, "Other")} for s in skills],
    }


def match(resume_text: str, jd_text: str) -> dict:
    resume_skills, jd_skills = find_skills(resume_text), find_skills(jd_text)
    matched = sorted(resume_skills & jd_skills)
    missing = sorted(jd_skills - resume_skills)
    extra = sorted(resume_skills - jd_skills)
    skill_score = len(matched) / len(jd_skills) * 100 if jd_skills else 0

    jd_top = [w for w, _ in Counter(keywords(jd_text)).most_common(25)]
    resume_kw = set(keywords(resume_text))
    kw_hit = [w for w in jd_top if w in resume_kw]
    kw_miss = [w for w in jd_top if w not in resume_kw]
    kw_score = len(kw_hit) / len(jd_top) * 100 if jd_top else 0

    overall = 0.7 * skill_score + 0.3 * kw_score if jd_skills else kw_score
    return {
        "overall_score": round(overall),
        "skill_score": round(skill_score),
        "keyword_score": round(kw_score),
        "matched_skills": matched,
        "missing_skills": missing,
        "extra_skills": extra,
        "keywords_found": kw_hit,
        "keywords_missing": kw_miss,
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze")
async def analyze(resume: UploadFile = File(...), job_description: str = Form(...)):
    if len(job_description.strip()) < 20:
        raise HTTPException(400, "Paste a longer job description.")
    text = read_file(resume, await resume.read())
    if len(text.strip()) < 50:
        raise HTTPException(400, "No readable text found. Scanned PDFs are not supported.")
    return {"profile": extract_info(text), "match": match(text, job_description)}
