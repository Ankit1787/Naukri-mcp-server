import csv
import re
import json
from pathlib import Path


# ============================================================
# FILE CONFIGURATION
# ============================================================

INPUT_FILE = Path("naukri/naukri_filtered_jobs.csv")

OUTPUT_DIR = Path("naukri")
OUTPUT_DIR.mkdir(exist_ok=True)

OUTPUT_JSON = OUTPUT_DIR / "processed_jobs.json"


# ============================================================
# CANDIDATE PROFILE
# ============================================================

CORE_SKILLS = {
    "python",
    "machine learning",
    "deep learning",
    "generative ai",
    "genai",
    "llm",
    "rag",
    "nlp",
    "langchain",
    "embeddings",
    "transformers",
    "tensorflow",
    "pytorch",
    "pandas",
    "numpy",
    "scikit-learn",
    "streamlit",
    "aws",
    "azure",
    "gcp",
    "jenkins",
    "linux",
}


ADVANCED_SKILLS = {
    "langgraph",
    "mcp",
    "fastapi",
    "docker",
    "kubernetes",
    "vector database",
    "openai",
    "gemini",
    "faiss",
    "chromadb",
    "mlops",
    "autogen",
    "hugging face",
}


TARGET_LOCATIONS = {
    "bangalore",
    "bengaluru",
    "hyderabad",
    "pune",
    "noida",
    "gurgaon",
    "gurugram",
    "remote",
    "ahmedabad",
    "indore",
    "delhi",
    "new delhi",
    "mumbai",
    "navi mumbai",
}


TARGET_TITLE_PATTERNS = [
    r"\bai\b",
    r"\bai\s*/\s*ml\b",
    r"\bai\s+ml\b",
    r"\bgen\s*ai\b",
    r"\bgenerative\s+ai\b",
    r"\bmachine\s+learning\b",
    r"\bml\s+engineer\b",
    r"\bllm\b",
    r"\brag\b",
    r"\bnlp\b",
    r"\bdeep\s+learning\b",
    r"\bartificial intelligence\b",
]


# ============================================================
# NORMALIZATION
# ============================================================

def normalize(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


# ============================================================
# SKILL EXTRACTION
# ============================================================

def extract_skills(text):

    text = normalize(text).lower()

    skill_patterns = [

        # -----------------------------
        # GenAI / LLM
        # -----------------------------

        (
            "retrieval augmented generation",
            r"\bretrieval[\s-]+augmented[\s-]+generation\b"
        ),

        (
            "generative ai",
            r"\bgenerative\s+ai\b"
        ),

        (
            "genai",
            r"\bgen\s*ai\b|\bgenai\b"
        ),

        (
            "large language models",
            r"\blarge\s+language\s+models?\b"
        ),

        (
            "llm",
            r"\bllms?\b"
        ),

        (
            "rag",
            r"\brag\b|\bretrieval[-\s]+augmented\b"
        ),

        (
            "nlp",
            r"\bnlp\b|\bnatural\s+language\s+processing\b"
        ),

        (
            "embeddings",
            r"\bembeddings?\b"
        ),

        (
            "transformers",
            r"\btransformers?\b"
        ),

        (
            "hugging face",
            r"\bhugging\s*face\b"
        ),

        # -----------------------------
        # ML / AI
        # -----------------------------

        (
            "machine learning",
            r"\bmachine\s+learning\b"
        ),

        (
            "deep learning",
            r"\bdeep\s+learning\b"
        ),

        (
            "artificial intelligence",
            r"\bartificial\s+intelligence\b"
        ),

        (
            "data science",
            r"\bdata\s+science\b"
        ),

        # -----------------------------
        # Frameworks
        # -----------------------------

        (
            "langchain",
            r"\blangchain\b"
        ),

        (
            "langgraph",
            r"\blanggraph\b"
        ),

        (
            "autogen",
            r"\bautogen\b"
        ),

        (
            "fastapi",
            r"\bfastapi\b"
        ),

        (
            "streamlit",
            r"\bstreamlit\b"
        ),

        (
            "tensorflow",
            r"\btensorflow\b"
        ),

        (
            "pytorch",
            r"\bpytorch\b"
        ),

        (
            "scikit-learn",
            r"\bscikit[- ]learn\b"
        ),

        (
            "pandas",
            r"\bpandas\b"
        ),

        (
            "numpy",
            r"\bnumpy\b"
        ),

        # -----------------------------
        # Vector DB / Retrieval
        # -----------------------------

        (
            "vector database",
            r"\bvector\s+(?:database|db|store)\b"
        ),

        (
            "faiss",
            r"\bfaiss\b"
        ),

        (
            "chromadb",
            r"\bchroma(?:db)?\b"
        ),

        # -----------------------------
        # Programming
        # -----------------------------

        (
            "python",
            r"\bpython\b"
        ),

        (
            "java",
            r"\bjava\b"
        ),

        # -----------------------------
        # Cloud
        # -----------------------------

        (
            "aws",
            r"\baws\b"
        ),

        (
            "azure",
            r"\bazure\b"
        ),

        (
            "gcp",
            r"\bgcp\b|\bgoogle\s+cloud\b"
        ),

        (
            "openai",
            r"\bopenai\b"
        ),

        (
            "gemini",
            r"\bgemini\b"
        ),

        # -----------------------------
        # MLOps / Deployment
        # -----------------------------

        (
            "mlops",
            r"\bmlops\b|\bml[\s-]*ops\b"
        ),

        (
            "docker",
            r"\bdocker\b"
        ),

        (
            "kubernetes",
            r"\bkubernetes\b|\bk8s\b"
        ),

        (
            "jenkins",
            r"\bjenkins\b"
        ),

        (
            "linux",
            r"\blinux\b"
        ),

        (
            "mcp",
            r"\bmcp\b"
        ),
    ]

    found = []

    for name, pattern in skill_patterns:

        if re.search(pattern, text, re.I):
            found.append(name)

    return sorted(set(found))


# ============================================================
# EXPERIENCE PARSING
# ============================================================

def parse_experience(text):

    text = normalize(text).lower()

    # Example:
    # 3-6 years
    # 3 - 6 yrs
    # 3 to 6 years

    match = re.search(
        r"(\d+(?:\.\d+)?)\s*(?:-|to)\s*(\d+(?:\.\d+)?)"
        r"\s*(?:years?|yrs?)?",
        text,
        re.I,
    )

    if match:

        return (
            float(match.group(1)),
            float(match.group(2)),
        )

    # Example:
    # 5 years

    match = re.search(
        r"(\d+(?:\.\d+)?)\s*(?:yrs?|years?)",
        text,
        re.I,
    )

    if match:

        value = float(match.group(1))

        return value, value

    return None, None


# ============================================================
# EXPERIENCE SCORE
# Maximum = 15
# ============================================================

def experience_score(text):

    low, high = parse_experience(text)

    # Your target experience
    candidate_experience = 4.2

    if low is None:
        return 7

    # Candidate fits inside requested range
    if low <= candidate_experience <= high:
        return 15

    # Job requires slightly more experience
    if candidate_experience < low:

        gap = low - candidate_experience

        if gap <= 1:
            return 12

        if gap <= 2:
            return 7

        return 3

    # Candidate has more experience than requested
    gap = candidate_experience - high

    if gap <= 1:
        return 13

    if gap <= 2:
        return 10

    return 6


# ============================================================
# LOCATION SCORE
# Maximum = 10
# ============================================================

def location_score(location):

    text = normalize(location).lower()

    if not text:
        return 3

    if "remote" in text:
        return 10

    for loc in TARGET_LOCATIONS:

        if loc in text:
            return 10

    return 3


# ============================================================
# TITLE SCORE
# Maximum = 25
# ============================================================

def title_score(title):

    title = normalize(title).lower()

    # Strongest target roles
    if (
        "genai" in title
        or "gen ai" in title
        or "generative ai" in title
        or "llm" in title
    ):
        return 25

    # RAG / NLP / ML
    if (
        "rag" in title
        or "nlp" in title
        or "machine learning" in title
        or "ml engineer" in title
    ):
        return 22

    # AI / ML
    if any(
        re.search(pattern, title, re.I)
        for pattern in TARGET_TITLE_PATTERNS
    ):
        return 20

    return 0


# ============================================================
# SKILL SCORE
#
# Core skills     = maximum 30
# Advanced skills = maximum 20
#
# TOTAL            = 50
# ============================================================

def skill_score(job_skills):

    job_skill_set = set(job_skills)

    matched_core = sorted(
        job_skill_set & CORE_SKILLS
    )

    matched_advanced = sorted(
        job_skill_set & ADVANCED_SKILLS
    )

    # Core:
    # 6 points per skill
    # Maximum = 30
    core_points = min(
        30,
        len(matched_core) * 6
    )

    # Advanced:
    # 4 points per skill
    # Maximum = 20
    advanced_points = min(
        20,
        len(matched_advanced) * 4
    )

    total = core_points + advanced_points

    return (
        total,
        matched_core,
        matched_advanced,
    )


# ============================================================
# POSTED DATE SCORE
# Maximum = 5
# ============================================================

def posted_score(posted):

    text = normalize(posted).lower()

    if not text:
        return 0

    if (
        "today" in text
        or "hour" in text
        or "1 day" in text
        or "2 days" in text
        or "3 days" in text
        or "4 days" in text
        or "5 days" in text
        or "6 days" in text
    ):
        return 5

    if "1 week" in text:
        return 3

    return 1


# ============================================================
# MAIN MATCHING ENGINE
# ============================================================

def calculate_match(job):

    title = normalize(
        job.get("title")
    )

    description = normalize(
        job.get("description")
    )

    skills_text = normalize(
        job.get("skills")
    )

    # Combine all available job information
    combined = (
        f"{title} "
        f"{description} "
        f"{skills_text}"
    ).lower()

    # Extract skills from the COMPLETE job content
    job_skills = extract_skills(
        combined
    )

    candidate_skills = (
        CORE_SKILLS |
        ADVANCED_SKILLS
    )

    # --------------------------------------------------------
    # Matched / Missing Skills
    # --------------------------------------------------------

    matched = sorted(
        set(job_skills) &
        candidate_skills
    )

    missing = sorted(
        candidate_skills -
        set(job_skills)
    )

    # --------------------------------------------------------
    # Scores
    # --------------------------------------------------------

    title_points = title_score(
        title
    )

    skill_result = skill_score(
        job_skills
    )

    skill_points = skill_result[0]

    matched_core = skill_result[1]

    matched_advanced = skill_result[2]

    exp_points = experience_score(
        job.get("experience", "")
    )

    loc_points = location_score(
        job.get("location", "")
    )

    posted_points = posted_score(
        job.get("posted", "")
    )

    # --------------------------------------------------------
    # FINAL SCORE
    #
    # Title       = 25
    # Skills      = 50
    # Experience  = 15
    # Location    = 10
    #
    # TOTAL       = 100
    # --------------------------------------------------------

    score = (
        title_points
        + skill_points
        + exp_points
        + loc_points
    )

    score = min(
        100,
        int(score)
    )

    # --------------------------------------------------------
    # PRIORITY
    # --------------------------------------------------------

    if score >= 80:

        priority = "HIGH"

    elif score >= 65:

        priority = "MEDIUM"

    elif score >= 50:

        priority = "LOW"

    else:

        priority = "SKIP"

    # --------------------------------------------------------
    # RECOMMENDATION
    # --------------------------------------------------------

    if score >= 80:

        recommendation = "APPLY"

    elif score >= 65:

        recommendation = "CONSIDER"

    elif score >= 50:

        recommendation = "LOW PRIORITY"

    else:

        recommendation = "SKIP"

    # --------------------------------------------------------
    # Save detailed scoring
    # --------------------------------------------------------

    job["extracted_skills"] = job_skills

    job["matched_skills"] = matched

    job["matched_core_skills"] = matched_core

    job["matched_advanced_skills"] = matched_advanced

    job["missing_skills"] = missing[:15]

    job["title_score"] = title_points

    job["skill_score"] = skill_points

    job["experience_score"] = exp_points

    job["location_score"] = loc_points

    job["posted_score"] = posted_points

    job["match_score"] = score

    job["priority"] = priority

    job["recommendation"] = recommendation

    job["application_status"] = (
        job.get(
            "application_status",
            "Not Applied"
        )
    )

    return job


# ============================================================
# MAIN
# ============================================================

def main():

    if not INPUT_FILE.exists():

        raise FileNotFoundError(
            f"Input CSV not found: "
            f"{INPUT_FILE.resolve()}\n"
            f"Run scraper.py first."
        )

    # --------------------------------------------------------
    # Read CSV
    # --------------------------------------------------------

    with INPUT_FILE.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        jobs = list(
            csv.DictReader(f)
        )

    # --------------------------------------------------------
    # Process jobs
    # --------------------------------------------------------

    processed = [
        calculate_match(job)
        for job in jobs
    ]

    # --------------------------------------------------------
    # Sort by match score
    # --------------------------------------------------------

    processed.sort(
        key=lambda x: (
            x["match_score"],
            x["title_score"],
            x["skill_score"],
        ),
        reverse=True
    )

    # --------------------------------------------------------
    # Save JSON
    # --------------------------------------------------------

    OUTPUT_JSON.write_text(
        json.dumps(
            processed,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    # --------------------------------------------------------
    # Console output
    # --------------------------------------------------------

    print("=" * 70)
    print("JOB PROCESSING COMPLETE")
    print("=" * 70)

    print(
        f"Input jobs     : {len(jobs)}"
    )

    print(
        f"Processed jobs : {len(processed)}"
    )

    print(
        f"Output         : "
        f"{OUTPUT_JSON.resolve()}"
    )

    print("=" * 70)

    print("\nTOP 10 JOBS")

    for i, job in enumerate(
        processed[:10],
        1
    ):

        print(
            f"{i:02}. "
            f"{job.get('title')} | "
            f"{job.get('company')} | "
            f"{job.get('location')} | "
            f"Score: {job.get('match_score')} | "
            f"{job.get('priority')} | "
            f"{job.get('recommendation')}"
        )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()