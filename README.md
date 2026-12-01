# Resume Intelligence – AI Resume Analyzer
 
Upload a resume, paste a job description, and see how well they match. The app extracts key details from the resume, compares skills against the job posting, calculates a keyword-based match score, and lists the skills that are missing.
 
## Features
 
- **Resume parsing:** reads PDF and TXT files and extracts name, email, phone, years of experience, education, organizations and skills.
- **Skill matching:** detects about 130 skills (languages, web, data and AI, databases, cloud, practices, soft skills) in both the resume and the job description, including aliases such as `sklearn`, `k8s` and `reactjs`.
- **Keyword score:** compares the top 25 nouns in the job description against the resume.
- **Match score:** 70% skill match plus 30% keyword match.
- **Missing skills:** shows matched skills, missing skills, extra skills and missing keywords.
- **React interface:** drag-and-drop upload, score dial and color-coded skill chips.
## Tech stack
 
| Layer | Tools |
|-------|-------|
| Backend | Python, FastAPI, spaCy (`en_core_web_sm`), PyMuPDF |
| Frontend | React 18, Vite |
 
## Project structure
 
```
resume-intelligence/
├── backend/
│   ├── main.py             # API, NLP and scoring logic
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── main.jsx
│       ├── App.jsx         # UI components
│       └── styles.css
└── README.md
```
 
## Prerequisites
 
- Python 3.9 or newer
- Node.js 18 or newer
## Setup and run
 
Use two terminals, one for the backend and one for the frontend.
 
### 1. Backend
 
```bash
cd backend
python -m venv venv
 
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate
 
pip install -r requirements.txt
python -m spacy download en_core_web_sm
uvicorn main:app --reload --port 8000
```
 
The API runs at http://localhost:8000 and interactive docs are at http://localhost:8000/docs.
 
### 2. Frontend
 
```bash
cd frontend
npm install
npm run dev
```
 
Open http://localhost:5173.
 
## How to use
 
1. Drop a resume (PDF or TXT) onto the upload area.
2. Paste the full job description.
3. Select **Analyze resume**.
4. Review the match score, matched and missing skills, and the extracted profile.
## API
 
### `POST /analyze`
 
Form data (`multipart/form-data`):
 
| Field | Type | Description |
|-------|------|-------------|
| `resume` | file | PDF or TXT resume |
| `job_description` | string | Job posting text (at least 20 characters) |
 
Example:
 
```bash
curl -X POST http://localhost:8000/analyze \
  -F "resume=@resume.pdf" \
  -F "job_description=We need a Python developer with FastAPI, Docker and AWS experience."
```
 
Response (shortened):
 
```json
{
  "profile": {
    "name": "Jane Doe",
    "email": "jane@example.com",
    "phone": "9876543210",
    "experience_years": 3,
    "education": ["B.Tech"],
    "organizations": ["Acme Corp"],
    "skills": [{ "name": "python", "category": "Languages" }]
  },
  "match": {
    "overall_score": 62,
    "skill_score": 67,
    "keyword_score": 48,
    "matched_skills": ["python", "fastapi"],
    "missing_skills": ["aws"],
    "extra_skills": ["react"],
    "keywords_found": ["developer"],
    "keywords_missing": ["experience"]
  }
}
```
 
### `GET /health`
 
Returns `{"status": "ok"}`.
 
## How scoring works
 
```
skill_score   = matched skills / skills required by the job description × 100
keyword_score = job description keywords found in resume / top 25 keywords × 100
overall_score = 0.7 × skill_score + 0.3 × keyword_score
```
 
If the job description contains no recognized skills, the overall score falls back to the keyword score.
 
## Customization
 
- **Add skills:** edit the `SKILLS` dictionary in `backend/main.py`.
- **Add aliases:** edit the `ALIASES` dictionary in the same file.
- **Change score weights:** edit the `overall` line in the `match()` function.
- **Change the API address:** edit the `API` constant at the top of `frontend/src/App.jsx`.
## Troubleshooting
 
| Problem | Fix |
|---------|-----|
| "Can't reach the API" in the UI | Make sure the backend is running on port 8000. |
| `OSError: Can't find model 'en_core_web_sm'` | Run `python -m spacy download en_core_web_sm` inside the activated virtual environment. |
| "No readable text found" | The PDF is probably a scanned image. OCR is not supported. |
| CORS error in the browser console | Run the frontend on port 5173, or add your origin to `allow_origins` in `backend/main.py`. |
 
## Limitations
 
- Skill detection uses a fixed skill list, so skills not in the list are not recognized.
- Name and organization extraction depend on spaCy's small model and can be wrong on unusual resume layouts.
- Scanned PDFs are not supported.
## Possible improvements
 
- OCR support for scanned resumes
- Semantic matching with sentence embeddings
- Section detection (experience, projects, education)
- Exporting the report as PDF
 