"""Resume upload, structured extraction, analysis, and resume-driven recommendations."""

import io
import re
import uuid
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.models import (
    ActivityLog,
    Assessment,
    Career,
    CareerSkillRequirement,
    LearningResource,
    ResourceSkill,
    Skill,
    StudentProfile,
    User,
)
from app.schemas.student import (
    ProjectItem,
    ResumeAssessmentRecommendation,
    ResumeCandidateInfo,
    ResumeCareerRecommendation,
    ResumeCourseRecommendation,
    ResumeExtraSection,
    ResumeInsightsResponse,
    ResumeSectionCheck,
    ResumeSkillMatch,
    ResumeSyncRequest,
)
from fastapi import HTTPException, UploadFile, status
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

ALLOWED_RESUME_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
MAX_RESUME_BYTES = 5 * 1024 * 1024
RESUME_UPLOAD_ROOT = Path(__file__).resolve().parents[2] / "uploads" / "resumes"

SKILL_SYNONYMS: dict[str, list[str]] = {
    "python": [
        "python",
        "pandas",
        "numpy",
        "scipy",
        "pytest",
        "pydantic",
        "jupyter",
        "asyncio",
    ],
    "machine learning": [
        "machine learning",
        "scikit-learn",
        "sklearn",
        "xgboost",
        "lightgbm",
        "random forest",
        "regression",
        "classification",
        "feature engineering",
        "ml",
    ],
    "deep learning & llms": [
        "deep learning",
        "pytorch",
        "tensorflow",
        "keras",
        "neural network",
        "neural networks",
        "transformer",
        "transformers",
        "llm",
        "llms",
        "langchain",
        "langgraph",
        "hugging face",
        "huggingface",
        "rag",
        "generative ai",
        "genai",
        "nlp",
        "natural language processing",
        "ollama",
    ],
    "fastapi & rest apis": [
        "fastapi",
        "rest api",
        "rest apis",
        "restful",
        "uvicorn",
        "flask",
        "django",
        "openapi",
        "swagger",
        "microservices",
        "backend",
    ],
    "react.js & typescript": [
        "react",
        "react.js",
        "reactjs",
        "typescript",
        "javascript",
        "next.js",
        "nextjs",
        "tailwind",
        "tailwindcss",
        "vite",
        "frontend",
    ],
    "sql & relational databases": [
        "sql",
        "postgresql",
        "postgres",
        "mysql",
        "sqlite",
        "relational database",
        "relational databases",
        "sqlalchemy",
        "database",
        "query optimization",
    ],
    "docker & devops": [
        "docker",
        "kubernetes",
        "k8s",
        "ci/cd",
        "github actions",
        "aws",
        "azure",
        "gcp",
        "linux",
        "terraform",
        "devops",
        "containerization",
    ],
    "data structures & algorithms": [
        "data structures",
        "algorithms",
        "dsa",
        "leetcode",
        "dynamic programming",
        "time complexity",
        "graph",
        "binary search",
    ],
    "system design": [
        "system design",
        "distributed systems",
        "caching",
        "redis",
        "kafka",
        "load balancing",
        "scalability",
        "architecture",
    ],
    "data visualization": [
        "data visualization",
        "matplotlib",
        "seaborn",
        "plotly",
        "tableau",
        "power bi",
        "powerbi",
        "dashboard",
        "recharts",
    ],
    "problem solving": [
        "problem solving",
        "debugging",
        "troubleshooting",
        "analytical",
        "root cause",
    ],
    "communication": [
        "communication",
        "technical writing",
        "presentation",
        "documentation",
        "mentoring",
        "collaboration",
    ],
}

ADDITIONAL_TECH_KEYWORDS: list[str] = [
    "Java",
    "C++",
    "C#",
    "Go",
    "Rust",
    "Spring Boot",
    "Node.js",
    "Express",
    "MongoDB",
    "Redis",
    "Kafka",
    "GraphQL",
    "HTML",
    "CSS",
    "Git",
    "GitHub",
    "Linux",
    "Pandas",
    "NumPy",
    "Scikit-learn",
    "PyTorch",
    "TensorFlow",
    "LangChain",
    "LangGraph",
    "Hugging Face",
    "AWS",
    "Azure",
    "GCP",
    "Kubernetes",
    "Terraform",
    "Power BI",
    "Tableau",
    "Figma",
    "Cybersecurity",
    "Flutter",
    "React Native",
    "Kotlin",
    "Swift",
]

EXTRA_INTEREST_KEYWORDS: list[tuple[str, list[str]]] = [
    ("Generative AI", ["generative ai", "genai", "llm", "llms", "langgraph", "langchain", "rag"]),
    ("Machine Learning", ["machine learning", "scikit-learn", "xgboost", "tensorflow", "pytorch"]),
    ("Full Stack Web", ["full stack", "full-stack", "react", "fastapi", "node.js", "express"]),
    ("Cloud & DevOps", ["aws", "azure", "gcp", "docker", "kubernetes", "devops", "cloud"]),
    ("Data Science", ["data science", "pandas", "numpy", "jupyter", "tableau", "power bi"]),
    ("Backend Engineering", ["fastapi", "django", "flask", "spring boot", "microservices", "rest api"]),
    ("Cybersecurity", ["cybersecurity", "cyber security", "penetration testing", "owasp", "network security"]),
    ("Java", ["java", "spring", "spring boot"]),
    ("C++", ["c++"]),
    ("Mobile Development", ["android", "flutter", "react native", "kotlin", "swift"]),
    ("UI/UX Design", ["figma", "ui/ux", "wireframe", "prototyping"]),
]

SECTION_ALIASES: list[tuple[str, tuple[str, ...]]] = [
    ("summary", ("summary", "professional summary", "career summary", "objective", "career objective", "about", "about me", "profile")),
    ("skills", ("skills", "technical skills", "core competencies", "technologies", "tech stack", "tools & technologies", "key skills")),
    ("interests", ("interests", "areas of interest", "hobbies", "hobbies & interests", "career interests")),
    ("education", ("education", "academic background", "academics", "qualifications", "educational qualifications")),
    ("experience", ("experience", "work experience", "employment", "internships", "internship", "professional experience", "work history")),
    ("projects", ("projects", "academic projects", "key projects", "personal projects", "selected projects")),
    ("certifications", ("certifications", "certificates", "licenses", "licenses & certifications", "courses", "trainings")),
    ("achievements", ("achievements", "awards", "honors", "honors & awards", "accomplishments")),
]


def _sanitize_filename(name: str) -> str:
    base = Path(name or "resume").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned[:100] or "resume"


def _contains_keyword(text_lower: str, keyword: str) -> bool:
    kw = keyword.strip().lower()
    if not kw:
        return False
    pattern = rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])"
    return re.search(pattern, text_lower) is not None


def _extract_pdf_text(content: bytes) -> str:
    reader = PdfReader(io.BytesIO(content))
    pages = [(page.extract_text() or "").strip() for page in reader.pages]
    return "\n".join(p for p in pages if p)


def _extract_docx_text(content: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        if "word/document.xml" not in archive.namelist():
            return ""
        xml_bytes = archive.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    paragraphs: list[str] = []
    for para in root.iter():
        if para.tag.endswith("}p") or para.tag == "p":
            texts = [
                node.text
                for node in para.iter()
                if (node.tag.endswith("}t") or node.tag == "t") and node.text
            ]
            joined = "".join(texts).strip()
            if joined:
                paragraphs.append(joined)
    return "\n".join(paragraphs)


def extract_resume_text(filename: str, content: bytes) -> str:
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_RESUME_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported resume format. Upload PDF, DOCX, TXT, or MD.",
        )
    try:
        if ext == ".pdf":
            raw_text = _extract_pdf_text(content)
        elif ext == ".docx":
            raw_text = _extract_docx_text(content)
        else:
            raw_text = content.decode("utf-8", errors="replace")
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Could not read resume file: {exc}",
        ) from exc

    normalized = re.sub(r"[ \t]+", " ", raw_text)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized).strip()
    if len(normalized) < 15:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No readable text found in resume. Please upload a text-based PDF, DOCX, or TXT file.",
        )
    return normalized


def _extract_candidate_info(text: str) -> ResumeCandidateInfo:
    email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    phone_match = re.search(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)?\d{3}[\s.-]?\d{4,6}", text)
    raw_links = re.findall(
        r"(?:https?://[^\s,;)\]>]+|(?:github\.com|linkedin\.com/in)/[^\s,;)\]>]+)",
        text,
        flags=re.IGNORECASE,
    )
    links: list[str] = []
    for lnk in raw_links:
        cleaned = lnk.rstrip(".,;:")
        if cleaned.lower().startswith(("github.com", "linkedin.com")):
            cleaned = f"https://{cleaned}"
        if cleaned not in links:
            links.append(cleaned)

    name: str | None = None
    skip_words = {"resume", "curriculum vitae", "cv", "summary", "skills", "education", "experience", "projects"}
    for line in text.splitlines()[:6]:
        stripped = line.strip(" -|•")
        if not stripped or "@" in stripped or "http" in stripped.lower():
            continue
        if stripped.lower() in skip_words or ":" in stripped:
            continue
        if re.search(r"\d{4,}", stripped):
            continue
        words = stripped.split()
        if 1 <= len(words) <= 4 and len(stripped) <= 48:
            name = stripped
            break

    return ResumeCandidateInfo(
        name=name,
        email=email_match.group(0) if email_match else None,
        phone=phone_match.group(0).strip() if phone_match else None,
        links=links[:6],
    )


def _match_heading(line: str) -> tuple[str | None, str | None, str | None]:
    """Return (canonical_section_key, custom_heading, inline_remainder)."""
    stripped = line.strip(" :-–—•*")
    if not stripped or len(stripped) > 75:
        return None, None, None

    # Check inline "Heading: remainder"
    if ":" in line:
        left, right = line.split(":", 1)
        left_clean = left.strip(" :-–—•*").lower()
        for key, aliases in SECTION_ALIASES:
            if left_clean in aliases:
                return key, None, right.strip() or None

    low = stripped.lower()
    for key, aliases in SECTION_ALIASES:
        if low in aliases:
            return key, None, None

    # Standalone uppercase heading (not already matched)
    if line.strip().isupper() and 1 <= len(stripped.split()) <= 4 and not re.search(r"\d", stripped):
        return None, stripped.title(), None

    return None, None, None


def _split_resume_sections(text: str) -> tuple[dict[str, list[str]], list[ResumeExtraSection]]:
    buckets: dict[str, list[str]] = {
        "header": [],
        "summary": [],
        "skills": [],
        "interests": [],
        "education": [],
        "experience": [],
        "projects": [],
        "certifications": [],
        "achievements": [],
    }
    extras: dict[str, list[str]] = {}
    current_key = "header"
    current_extra: str | None = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        matched_key, custom_heading, inline_val = _match_heading(line)
        if matched_key:
            current_key = matched_key
            current_extra = None
            if inline_val:
                buckets[current_key].append(inline_val)
            continue
        if custom_heading:
            current_key = "__extra__"
            current_extra = custom_heading
            extras.setdefault(custom_heading, [])
            continue

        if current_key == "__extra__" and current_extra:
            extras[current_extra].append(line)
        else:
            buckets.setdefault(current_key, []).append(line)

    extra_sections = [
        ResumeExtraSection(heading=h, items=items[:10])
        for h, items in extras.items()
        if items
    ]
    return buckets, extra_sections


def _parse_projects(lines: list[str]) -> list[ProjectItem]:
    projects: list[ProjectItem] = []
    for line in lines:
        cleaned = line.lstrip("•-*0123456789. ").strip()
        if len(cleaned) < 3:
            continue
        if any(sep in cleaned for sep in (" — ", " - ", ": ", " | ")):
            parts = re.split(r"\s+[—\-|]\s+|:\s+", cleaned, maxsplit=1)
            title = parts[0].strip()[:150]
            summary = parts[1].strip()[:480] if len(parts) > 1 else ""
        else:
            title = cleaned[:150]
            summary = ""
        if title and not any(p.title.lower() == title.lower() for p in projects):
            projects.append(ProjectItem(title=title, summary=summary))
    return projects[:8]


def _extract_education_lines(lines: list[str], full_text: str) -> list[str]:
    cleaned = [ln.lstrip("•-* ").strip() for ln in lines if ln.strip()]
    if cleaned:
        return cleaned[:8]
    fallback: list[str] = []
    edu_pattern = re.compile(
        r"\b(b\.?tech|b\.?e\.?|b\.?sc|m\.?tech|m\.?sc|bachelor|master|university|institute|college|cgpa|gpa)\b",
        flags=re.IGNORECASE,
    )
    for ln in full_text.splitlines():
        if edu_pattern.search(ln):
            val = ln.strip()
            if val and val not in fallback:
                fallback.append(val)
    return fallback[:6]


def _extract_explicit_interests(interest_lines: list[str], full_text: str) -> list[str]:
    found: list[str] = []
    for line in interest_lines:
        raw_items = re.split(r"[,;|•/]+", line.lstrip("•-* ").strip())
        for item in raw_items:
            cleaned = item.strip(" .")
            if 2 <= len(cleaned) <= 45:
                found.append(cleaned)

    for line in full_text.splitlines():
        match = re.match(
            r"^\s*(?:interests?|areas\s+of\s+interest|hobbies|focus\s+areas?)\s*[:\-]\s*(.+)$",
            line.strip(),
            flags=re.IGNORECASE,
        )
        if not match:
            continue
        for item in re.split(r"[,;|•/]+", match.group(1)):
            cleaned = item.strip(" .")
            if 2 <= len(cleaned) <= 45:
                found.append(cleaned)
    return found


def _extract_additional_skills(
    text: str,
    skill_lines: list[str],
    platform_skill_names: set[str],
) -> list[str]:
    text_lower = text.lower()
    platform_lower = {s.lower() for s in platform_skill_names}
    found: list[str] = []
    seen_low: set[str] = set()

    def _add(label: str) -> None:
        cleaned = label.strip(" .•-*")
        low = cleaned.lower()
        if not cleaned or len(cleaned) > 40 or low in platform_lower or low in seen_low:
            return
        seen_low.add(low)
        found.append(cleaned)

    for kw in ADDITIONAL_TECH_KEYWORDS:
        if _contains_keyword(text_lower, kw):
            _add(kw)

    for line in skill_lines:
        # Strip sub-labels like "Languages: Python, Java"
        content = line.split(":", 1)[1] if ":" in line else line
        for token in re.split(r"[,;|•]+", content):
            cleaned = token.strip()
            if 2 <= len(cleaned) <= 32:
                _add(cleaned)

    return found[:18]


def _build_resume_summary(
    detected_skills: list[ResumeSkillMatch],
    detected_interests: list[str],
    suggested_career: str | None,
) -> str:
    parts: list[str] = []
    if detected_skills:
        parts.append(
            f"Resume highlights strengths in {', '.join(s.skill_name for s in detected_skills[:4])}."
        )
    if detected_interests:
        parts.append(f"Key focus areas: {', '.join(detected_interests[:4])}.")
    if suggested_career:
        parts.append(f"Strongest career alignment: {suggested_career}.")
    return " ".join(parts) or "Resume uploaded and indexed for personalized recommendations."


def _evaluate_resume_quality(
    text: str,
    candidate: ResumeCandidateInfo,
    objective: str,
    detected_skills: list[ResumeSkillMatch],
    additional_skills: list[str],
    education: list[str],
    experience: list[str],
    projects: list[ProjectItem],
    certifications: list[str],
) -> tuple[int, list[ResumeSectionCheck], list[str], list[str]]:
    has_metrics = bool(re.search(r"\b\d+(?:\.\d+)?%|\b\d+\s*(?:users|ms|x|hours|projects)\b", text, re.IGNORECASE))
    total_skills = len(detected_skills) + len(additional_skills)
    checklist = [
        ResumeSectionCheck(
            section="Contact & Profile Links",
            present=bool(candidate.email or candidate.phone or candidate.links),
            detail=", ".join(filter(None, [candidate.email, candidate.phone])) or "No email/phone/links found",
        ),
        ResumeSectionCheck(
            section="Summary / Career Objective",
            present=bool(objective),
            detail="Included" if objective else "Add a concise 2-line career summary",
        ),
        ResumeSectionCheck(
            section="Technical & Core Skills",
            present=total_skills >= 2,
            detail=f"{total_skills} skills/tools extracted" if total_skills else "List your technical skills clearly",
        ),
        ResumeSectionCheck(
            section="Projects",
            present=len(projects) > 0,
            detail=f"{len(projects)} project(s) listed" if projects else "Add 2-3 hands-on technical projects",
        ),
        ResumeSectionCheck(
            section="Experience / Internships",
            present=len(experience) > 0,
            detail=f"{len(experience)} entry/bullet(s) found" if experience else "Add internships, lab work, or experience",
        ),
        ResumeSectionCheck(
            section="Education",
            present=len(education) > 0,
            detail=education[0][:60] if education else "Include degree, university, and graduation year",
        ),
        ResumeSectionCheck(
            section="Certifications / Achievements",
            present=len(certifications) > 0,
            detail=f"{len(certifications)} credential(s) found" if certifications else "Add relevant certifications or awards",
        ),
        ResumeSectionCheck(
            section="Quantified Impact Metrics",
            present=has_metrics,
            detail="Metrics found (e.g. %, scale, latency)" if has_metrics else "Include measurable results in project/work bullets",
        ),
    ]

    weights = [12, 10, 20, 16, 14, 12, 8, 8]
    score = sum(w for chk, w in zip(checklist, weights) if chk.present)

    strengths: list[str] = []
    if detected_skills:
        strengths.append(
            f"Matches {len(detected_skills)} verified SkillVista skill tracks: {', '.join(s.skill_name for s in detected_skills[:4])}."
        )
    if projects:
        strengths.append(f"Showcases {len(projects)} hands-on project(s) that demonstrate applied capability.")
    if experience:
        strengths.append("Includes practical work or internship experience.")
    if candidate.links:
        strengths.append(f"Includes clickable profile/portfolio link(s) ({len(candidate.links)} detected).")
    if has_metrics:
        strengths.append("Uses quantified impact numbers, which improves recruiter screening clarity.")

    suggestions: list[str] = []
    if not candidate.links:
        suggestions.append("Add GitHub, LinkedIn, or portfolio links so reviewers can verify your work.")
    if not objective:
        suggestions.append("Add a targeted 2-sentence Career Summary at the top highlighting your target role.")
    if not projects:
        suggestions.append("Add a Projects section detailing problem solved, stack used, and outcomes.")
    if not has_metrics:
        suggestions.append("Quantify impact in bullets (e.g. 'Reduced API latency by 35%' or 'Built 92% accurate classifier').")
    if not certifications:
        suggestions.append("List relevant certifications or complete a recommended certification from the catalog below.")
    if detected_skills:
        suggestions.append(
            f"Verify your resume claims by taking SkillVista assessments for {detected_skills[0].skill_name}."
        )

    return score, checklist, strengths[:5], suggestions[:5]


async def compute_resume_insights(
    db: AsyncSession,
    resume_text: str,
    file_name: str | None = None,
    uploaded_at: datetime | None = None,
    existing_profile_interests: list[str] | None = None,
) -> dict[str, Any]:
    text_lower = resume_text.lower()
    candidate_info = _extract_candidate_info(resume_text)
    sections, extra_sections = _split_resume_sections(resume_text)

    skills_res = await db.execute(select(Skill).order_by(Skill.name))
    skills = list(skills_res.scalars().all())

    detected_skills: list[ResumeSkillMatch] = []
    detected_skill_ids: set[uuid.UUID] = set()
    detected_skill_names: set[str] = set()

    for sk in skills:
        candidates = [sk.name.lower()] + SKILL_SYNONYMS.get(sk.name.lower(), [])
        hits: list[str] = []
        for kw in candidates:
            if _contains_keyword(text_lower, kw) and kw not in hits:
                hits.append(kw)
        if hits:
            detected_skill_ids.add(sk.id)
            detected_skill_names.add(sk.name)
            detected_skills.append(
                ResumeSkillMatch(
                    skill_id=str(sk.id),
                    skill_name=sk.name,
                    category=sk.category,
                    matched_keywords=hits[:5],
                )
            )

    additional_skills = _extract_additional_skills(
        resume_text,
        sections.get("skills", []),
        detected_skill_names,
    )

    # Combine detected domain interests + explicit interest lines + top matched skill names
    detected_interests: list[str] = []
    seen_interest_lower: set[str] = set()

    def _add_interest(label: str) -> None:
        cleaned = label.strip()
        low = cleaned.lower()
        if cleaned and low not in seen_interest_lower:
            seen_interest_lower.add(low)
            detected_interests.append(cleaned)

    for exp in _extract_explicit_interests(sections.get("interests", []), resume_text):
        _add_interest(exp)

    for label, keywords in EXTRA_INTEREST_KEYWORDS:
        if any(_contains_keyword(text_lower, kw) for kw in keywords):
            _add_interest(label)

    for sk_match in detected_skills[:4]:
        _add_interest(sk_match.skill_name)

    detected_interests = detected_interests[:12]

    resume_objective = " ".join(sections.get("summary", []))[:600]
    education = _extract_education_lines(sections.get("education", []), resume_text)
    experience = [ln.lstrip("•-* ").strip() for ln in sections.get("experience", []) if ln.strip()][:10]
    extracted_projects = _parse_projects(sections.get("projects", []))
    cert_lines = sections.get("certifications", []) + sections.get("achievements", [])
    extracted_certifications = list(
        dict.fromkeys(ln.lstrip("•-* ").strip() for ln in cert_lines if len(ln.strip()) >= 3)
    )[:10]

    # Score careers against resume skills + resume text keywords
    careers_res = await db.execute(
        select(Career)
        .options(selectinload(Career.skill_requirements).selectinload(CareerSkillRequirement.skill))
        .where(Career.is_active.is_(True))
    )
    careers = list(careers_res.scalars().all())
    recommended_careers: list[ResumeCareerRecommendation] = []
    career_target_skill_ids: dict[uuid.UUID, set[uuid.UUID]] = {}

    for car in careers:
        total_w = 0.0
        matched_w = 0.0
        matched_names: list[str] = []
        missing_names: list[str] = []
        req_ids: set[uuid.UUID] = set()
        for req in car.skill_requirements:
            if not req.skill:
                continue
            req_ids.add(req.skill_id)
            total_w += req.importance_weight
            if req.skill_id in detected_skill_ids:
                matched_w += req.importance_weight
                matched_names.append(req.skill.name)
            else:
                missing_names.append(req.skill.name)
        career_target_skill_ids[car.id] = req_ids

        skill_score = (matched_w / total_w) * 100.0 if total_w > 0 else 0.0
        career_tokens = {
            w.lower()
            for w in re.findall(r"[A-Za-z0-9+#]+", f"{car.title} {car.domain}")
            if len(w) > 2
        }
        token_hits = sum(1 for tok in career_tokens if _contains_keyword(text_lower, tok))
        text_bonus = min(25.0, token_hits * 8.0)
        combined = round(min(98.0, 0.78 * skill_score + text_bonus), 1)

        if combined > 0 or matched_names:
            recommended_careers.append(
                ResumeCareerRecommendation(
                    career_id=str(car.id),
                    career_title=car.title,
                    domain=car.domain,
                    match_score=combined,
                    matched_skills=matched_names,
                    missing_skills=missing_names[:4],
                )
            )

    recommended_careers.sort(key=lambda c: c.match_score, reverse=True)
    top_careers = recommended_careers[:4]
    suggested_career_goal = top_careers[0].career_title if top_careers else None

    # Expand relevant skill IDs to include next-step skills for the top matched career
    next_step_skill_ids: set[uuid.UUID] = set()
    for top_c in top_careers[:2]:
        try:
            cid = uuid.UUID(top_c.career_id)
            next_step_skill_ids.update(career_target_skill_ids.get(cid, set()) - detected_skill_ids)
        except ValueError:
            continue

    # Recommend interests not yet on profile (or complementary to top matched career)
    existing_low = {i.strip().lower() for i in (existing_profile_interests or []) if i.strip()}
    recommended_interests: list[str] = [
        item for item in detected_interests if item.lower() not in existing_low
    ]
    for car in top_careers[:2]:
        for ms in car.missing_skills[:2]:
            if ms.lower() not in existing_low and ms not in recommended_interests:
                recommended_interests.append(ms)
    recommended_interests = recommended_interests[:8]

    # Recommend assessments matching detected skills + next-step career skills
    assess_res = await db.execute(
        select(Assessment)
        .options(selectinload(Assessment.skill))
        .where(Assessment.is_published.is_(True))
    )
    recommended_assessments: list[ResumeAssessmentRecommendation] = []
    for a in assess_res.scalars().all():
        if not a.skill:
            continue
        if a.skill_id in detected_skill_ids:
            reason = f"Verify your resume skill in {a.skill.name} with an official assessment."
            priority = 0
        elif a.skill_id in next_step_skill_ids:
            reason = f"Important benchmark skill for {suggested_career_goal or 'your resume career path'}."
            priority = 1
        else:
            continue
        recommended_assessments.append(
            (
                priority,
                ResumeAssessmentRecommendation(
                    assessment_id=str(a.id),
                    title=a.title,
                    skill_name=a.skill.name,
                    difficulty=a.difficulty,
                    duration_minutes=a.duration_minutes,
                    reason=reason,
                ),
            )
        )
    recommended_assessments_sorted = [
        item[1] for item in sorted(recommended_assessments, key=lambda x: x[0])[:6]
    ]

    # Score curated courses, projects, certifications & articles
    res_query = await db.execute(
        select(LearningResource)
        .options(selectinload(LearningResource.skill_links).selectinload(ResourceSkill.skill))
        .where(LearningResource.is_active.is_(True))
    )
    resources = list(res_query.scalars().all())
    scored_courses: list[tuple[float, ResumeCourseRecommendation]] = []
    interest_tokens = {
        tok.lower()
        for item in detected_interests
        for tok in re.findall(r"[A-Za-z0-9+#]+", item)
        if len(tok) > 2
    }

    for r in resources:
        linked_names = [lk.skill.name for lk in r.skill_links if lk.skill]
        direct_skill_hits = [
            lk.skill.name
            for lk in r.skill_links
            if lk.skill and lk.skill_id in detected_skill_ids
        ]
        next_step_hits = [
            lk.skill.name
            for lk in r.skill_links
            if lk.skill and lk.skill_id in next_step_skill_ids
        ]

        res_text = f"{r.title} {r.description} {r.theory_notes or ''}".lower()
        interest_hits = sum(1 for tok in interest_tokens if _contains_keyword(res_text, tok))

        score = (
            len(direct_skill_hits) * 35.0
            + len(next_step_hits) * 22.0
            + min(30.0, interest_hits * 8.0)
        )
        if r.youtube_url:
            score += 4.0

        if score <= 0 and detected_skill_ids:
            continue

        matched_list = list(dict.fromkeys(direct_skill_hits + next_step_hits)) or linked_names[:3]
        if direct_skill_hits and next_step_hits:
            reason = (
                f"Builds on your resume skills ({', '.join(direct_skill_hits[:2])}) "
                f"and covers {next_step_hits[0]} for {suggested_career_goal or 'your target role'}."
            )
        elif direct_skill_hits:
            reason = f"Matches your resume skills & interests in {', '.join(direct_skill_hits[:3])}."
        elif next_step_hits and suggested_career_goal:
            reason = f"Bridges {next_step_hits[0]} for your resume-aligned role: {suggested_career_goal}."
        elif interest_hits > 0:
            reason = "Aligned with interests detected in your resume."
        else:
            reason = f"Recommended {r.resource_type} for your profile."

        scored_courses.append(
            (
                score,
                ResumeCourseRecommendation(
                    resource_id=str(r.id),
                    title=r.title,
                    resource_type=r.resource_type,
                    provider=r.provider,
                    difficulty=r.difficulty,
                    duration_hours=r.duration_hours,
                    url=r.url,
                    youtube_url=r.youtube_url,
                    theory_notes=r.theory_notes,
                    matched_skills=matched_list,
                    match_reason=reason,
                ),
            )
        )

    scored_courses.sort(key=lambda item: item[0], reverse=True)
    recommended_courses = [item[1] for item in scored_courses[:10]]

    summary = _build_resume_summary(detected_skills, detected_interests, suggested_career_goal)
    completeness_score, checklist, strengths, suggestions = _evaluate_resume_quality(
        text=resume_text,
        candidate=candidate_info,
        objective=resume_objective,
        detected_skills=detected_skills,
        additional_skills=additional_skills,
        education=education,
        experience=experience,
        projects=extracted_projects,
        certifications=extracted_certifications,
    )

    insights = ResumeInsightsResponse(
        file_name=file_name,
        uploaded_at=uploaded_at,
        summary=summary,
        resume_objective=resume_objective,
        extracted_text_preview=resume_text[:1500],
        extracted_text=resume_text[:12000],
        candidate_info=candidate_info,
        completeness_score=completeness_score,
        section_checklist=checklist,
        strengths=strengths,
        improvement_suggestions=suggestions,
        detected_skills=detected_skills,
        additional_skills=additional_skills,
        detected_interests=detected_interests,
        recommended_interests=recommended_interests,
        education=education,
        experience=experience,
        extracted_projects=extracted_projects,
        extracted_certifications=extracted_certifications,
        other_sections=extra_sections,
        suggested_career_goal=suggested_career_goal,
        recommended_careers=top_careers,
        recommended_assessments=recommended_assessments_sorted,
        recommended_courses=recommended_courses,
    )
    return insights.model_dump(mode="json")


def _merge_resume_into_profile(
    profile: StudentProfile,
    insights_payload: dict[str, Any],
    sync_interests: bool = True,
    sync_projects: bool = False,
    sync_certifications: bool = False,
    sync_career_goal: bool = True,
    sync_bio: bool = True,
) -> list[str]:
    synced_fields: list[str] = []

    if sync_interests:
        existing_interests = list(profile.interests or [])
        seen_low = {i.strip().lower() for i in existing_interests if i.strip()}
        added_any = False
        for interest in insights_payload.get("detected_interests", []):
            if interest.strip().lower() not in seen_low:
                existing_interests.append(interest)
                seen_low.add(interest.strip().lower())
                added_any = True
        if added_any:
            profile.interests = existing_interests
            synced_fields.append("interests")

    if sync_projects:
        existing_projects = list(profile.projects or [])
        seen_proj = {
            (p.get("title", "") if isinstance(p, dict) else str(p)).strip().lower()
            for p in existing_projects
        }
        added_proj = False
        for proj in insights_payload.get("extracted_projects", []):
            title = (proj.get("title", "") if isinstance(proj, dict) else str(proj)).strip()
            if title and title.lower() not in seen_proj:
                existing_projects.append(
                    {"title": title, "summary": proj.get("summary", "") if isinstance(proj, dict) else ""}
                )
                seen_proj.add(title.lower())
                added_proj = True
        if added_proj:
            profile.projects = existing_projects
            synced_fields.append("projects")

    if sync_certifications:
        existing_certs = list(profile.certifications or [])
        seen_certs = {
            (c.get("title", "") if isinstance(c, dict) else str(c)).strip().lower()
            for c in existing_certs
        }
        added_certs = False
        for cert_title in insights_payload.get("extracted_certifications", []):
            clean = str(cert_title).strip()
            if clean and clean.lower() not in seen_certs:
                existing_certs.append({"title": clean, "issuer": "From Resume"})
                seen_certs.add(clean.lower())
                added_certs = True
        if added_certs:
            profile.certifications = existing_certs
            synced_fields.append("certifications")

    if sync_career_goal and not (profile.career_goal or "").strip() and insights_payload.get("suggested_career_goal"):
        profile.career_goal = insights_payload["suggested_career_goal"]
        synced_fields.append("career_goal")

    if sync_bio and not (profile.bio or "").strip():
        bio_text = insights_payload.get("resume_objective") or insights_payload.get("summary")
        if bio_text:
            profile.bio = bio_text[:1500]
            synced_fields.append("bio")

    return synced_fields


async def upload_and_analyze_resume(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    file: UploadFile,
    apply_to_profile: bool = True,
) -> dict[str, Any]:
    orig_name = file.filename or "resume.pdf"
    ext = Path(orig_name).suffix.lower()
    if ext not in ALLOWED_RESUME_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Upload PDF, DOCX, TXT, or MD.",
        )

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded resume file is empty.")
    if len(content) > MAX_RESUME_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resume file exceeds the 5 MB limit.",
        )

    resume_text = extract_resume_text(orig_name, content)

    student_dir = RESUME_UPLOAD_ROOT / str(profile.id)
    student_dir.mkdir(parents=True, exist_ok=True)
    if profile.resume_stored_file:
        old_path = student_dir / Path(profile.resume_stored_file).name
        if old_path.is_file():
            old_path.unlink()

    safe_orig = _sanitize_filename(orig_name)
    stored_file = f"{uuid.uuid4().hex}_{safe_orig}"
    (student_dir / stored_file).write_bytes(content)
    uploaded_at = datetime.now(timezone.utc)

    insights_payload = await compute_resume_insights(
        db,
        resume_text=resume_text,
        file_name=safe_orig,
        uploaded_at=uploaded_at,
        existing_profile_interests=profile.interests or [],
    )

    profile.resume_file_name = safe_orig
    profile.resume_stored_file = stored_file
    profile.resume_uploaded_at = uploaded_at
    profile.resume_data = insights_payload

    if apply_to_profile:
        _merge_resume_into_profile(
            profile,
            insights_payload,
            sync_interests=True,
            sync_projects=True,
            sync_certifications=True,
            sync_career_goal=True,
            sync_bio=True,
        )

    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="resume_uploaded",
            description=f"Uploaded and analyzed resume ({safe_orig})",
            metadata_json={
                "file_name": safe_orig,
                "detected_skills": len(insights_payload.get("detected_skills", [])),
                "recommended_courses": len(insights_payload.get("recommended_courses", [])),
            },
        )
    )
    await db.commit()
    await db.refresh(profile)
    return insights_payload


async def sync_resume_to_profile(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    payload: ResumeSyncRequest,
) -> list[str]:
    if not profile.resume_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Upload a resume first before syncing fields to your profile.",
        )
    synced = _merge_resume_into_profile(
        profile,
        profile.resume_data,
        sync_interests=payload.sync_interests,
        sync_projects=payload.sync_projects,
        sync_certifications=payload.sync_certifications,
        sync_career_goal=payload.sync_career_goal,
        sync_bio=payload.sync_bio,
    )
    if synced:
        db.add(
            ActivityLog(
                user_id=user.id,
                action_type="resume_synced",
                description=f"Synced {', '.join(synced)} from resume to student profile",
                metadata_json={"fields": synced},
            )
        )
        await db.commit()
        await db.refresh(profile)
    return synced


def resolve_student_resume_path(profile: StudentProfile) -> Path:
    if not profile.resume_stored_file:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No resume uploaded yet.")
    safe_name = Path(profile.resume_stored_file).name
    student_dir = (RESUME_UPLOAD_ROOT / str(profile.id)).resolve()
    file_path = (student_dir / safe_name).resolve()
    if not str(file_path).startswith(str(student_dir)) or not file_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume file not found.")
    return file_path


async def delete_student_resume(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
) -> None:
    if profile.resume_stored_file:
        student_dir = (RESUME_UPLOAD_ROOT / str(profile.id)).resolve()
        file_path = (student_dir / Path(profile.resume_stored_file).name).resolve()
        if str(file_path).startswith(str(student_dir)) and file_path.is_file():
            file_path.unlink()

    profile.resume_file_name = None
    profile.resume_stored_file = None
    profile.resume_uploaded_at = None
    profile.resume_data = None
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="resume_removed",
            description="Removed uploaded resume from profile",
        )
    )
    await db.commit()
    await db.refresh(profile)


def serialize_resume_insights(profile: StudentProfile) -> ResumeInsightsResponse | None:
    if not profile.resume_file_name and not profile.resume_data:
        return None
    data = dict(profile.resume_data or {})
    data["file_name"] = profile.resume_file_name or data.get("file_name")
    data["uploaded_at"] = profile.resume_uploaded_at or data.get("uploaded_at")
    return ResumeInsightsResponse.model_validate(data)


async def refresh_resume_recommendations(
    db: AsyncSession,
    profile: StudentProfile,
) -> ResumeInsightsResponse:
    if not profile.resume_data or not profile.resume_data.get("extracted_text"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Upload a resume first to generate resume-based recommendations.",
        )
    refreshed = await compute_resume_insights(
        db,
        resume_text=profile.resume_data["extracted_text"],
        file_name=profile.resume_file_name,
        uploaded_at=profile.resume_uploaded_at,
        existing_profile_interests=profile.interests or [],
    )
    profile.resume_data = refreshed
    await db.commit()
    await db.refresh(profile)
    return ResumeInsightsResponse.model_validate(refreshed)
