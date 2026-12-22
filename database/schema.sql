-- AI Student Skill Management Platform — PostgreSQL Schema (17 Core Tables + AI Audit Logs)

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(32) NOT NULL DEFAULT 'student' CHECK (role IN ('student', 'admin', 'professor')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS student_profiles (
    id SERIAL PRIMARY KEY,
    user_id INTEGER UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    phone VARCHAR(30) DEFAULT '',
    location VARCHAR(120) DEFAULT '',
    university VARCHAR(180) DEFAULT '',
    degree VARCHAR(120) DEFAULT 'B.Tech Computer Science',
    semester VARCHAR(40) DEFAULT '8th Semester',
    cgpa NUMERIC(4,2) DEFAULT 8.50,
    bio TEXT DEFAULT '',
    certifications JSONB NOT NULL DEFAULT '[]'::jsonb,
    projects JSONB NOT NULL DEFAULT '[]'::jsonb,
    interests JSONB NOT NULL DEFAULT '[]'::jsonb,
    target_career_role VARCHAR(150) DEFAULT 'Data Scientist',
    completion_percentage INTEGER NOT NULL DEFAULT 0,
    overall_skill_score NUMERIC(5,2) NOT NULL DEFAULT 0,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS skills (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) UNIQUE NOT NULL,
    skill_type VARCHAR(32) NOT NULL DEFAULT 'technical' CHECK (skill_type IN ('technical', 'soft')),
    category VARCHAR(80) NOT NULL DEFAULT 'Core',
    description TEXT DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS student_skills (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    skill_id INTEGER NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    proficiency_level INTEGER NOT NULL DEFAULT 50 CHECK (proficiency_level BETWEEN 0 AND 100),
    years_experience NUMERIC(4,1) NOT NULL DEFAULT 0.5,
    source VARCHAR(40) NOT NULL DEFAULT 'self_assessed',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, skill_id)
);

CREATE TABLE IF NOT EXISTS assessments (
    id SERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    category VARCHAR(80) NOT NULL,
    description TEXT DEFAULT '',
    duration_minutes INTEGER NOT NULL DEFAULT 15,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS assessment_questions (
    id SERIAL PRIMARY KEY,
    assessment_id INTEGER NOT NULL REFERENCES assessments(id) ON DELETE CASCADE,
    skill_id INTEGER REFERENCES skills(id) ON DELETE SET NULL,
    question_text TEXT NOT NULL,
    options JSONB NOT NULL DEFAULT '[]'::jsonb,
    correct_option_index INTEGER NOT NULL DEFAULT 0,
    difficulty VARCHAR(32) NOT NULL DEFAULT 'Intermediate',
    weight INTEGER NOT NULL DEFAULT 10
);

CREATE TABLE IF NOT EXISTS assessment_attempts (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    assessment_id INTEGER NOT NULL REFERENCES assessments(id) ON DELETE CASCADE,
    answers JSONB NOT NULL DEFAULT '{}'::jsonb,
    score_percentage NUMERIC(5,2) NOT NULL DEFAULT 0,
    status VARCHAR(32) NOT NULL DEFAULT 'completed',
    submitted_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS assessment_results (
    id SERIAL PRIMARY KEY,
    attempt_id INTEGER UNIQUE NOT NULL REFERENCES assessment_attempts(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    total_questions INTEGER NOT NULL DEFAULT 0,
    correct_answers INTEGER NOT NULL DEFAULT 0,
    score_percentage NUMERIC(5,2) NOT NULL DEFAULT 0,
    skill_breakdown JSONB NOT NULL DEFAULT '{}'::jsonb,
    strengths JSONB NOT NULL DEFAULT '[]'::jsonb,
    weaknesses JSONB NOT NULL DEFAULT '[]'::jsonb,
    ai_explanation TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS career_roles (
    id SERIAL PRIMARY KEY,
    title VARCHAR(150) UNIQUE NOT NULL,
    description TEXT NOT NULL,
    industry VARCHAR(100) NOT NULL DEFAULT 'Technology & AI',
    avg_salary_range VARCHAR(80) DEFAULT '',
    demand_level VARCHAR(40) DEFAULT 'High',
    tags JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS career_required_skills (
    id SERIAL PRIMARY KEY,
    career_role_id INTEGER NOT NULL REFERENCES career_roles(id) ON DELETE CASCADE,
    skill_id INTEGER NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    required_level INTEGER NOT NULL DEFAULT 80 CHECK (required_level BETWEEN 0 AND 100),
    importance_weight NUMERIC(4,2) NOT NULL DEFAULT 1.0,
    UNIQUE (career_role_id, skill_id)
);

CREATE TABLE IF NOT EXISTS skill_gap_results (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    career_role_id INTEGER NOT NULL REFERENCES career_roles(id) ON DELETE CASCADE,
    skill_name VARCHAR(120) NOT NULL,
    current_level INTEGER NOT NULL DEFAULT 0,
    required_level INTEGER NOT NULL DEFAULT 80,
    gap_score INTEGER NOT NULL DEFAULT 0,
    priority VARCHAR(32) NOT NULL DEFAULT 'Medium',
    status VARCHAR(32) NOT NULL DEFAULT 'needs_improvement',
    analyzed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS career_recommendations (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    career_role_id INTEGER NOT NULL REFERENCES career_roles(id) ON DELETE CASCADE,
    match_score NUMERIC(5,2) NOT NULL,
    skill_similarity NUMERIC(5,2) NOT NULL DEFAULT 0,
    interest_alignment NUMERIC(5,2) NOT NULL DEFAULT 0,
    rationale TEXT NOT NULL DEFAULT '',
    next_steps JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS learning_resources (
    id SERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    provider VARCHAR(120) NOT NULL,
    skill_id INTEGER REFERENCES skills(id) ON DELETE SET NULL,
    skill_name VARCHAR(120) NOT NULL,
    resource_type VARCHAR(40) NOT NULL DEFAULT 'Course',
    difficulty VARCHAR(40) NOT NULL DEFAULT 'Intermediate',
    estimated_hours INTEGER NOT NULL DEFAULT 12,
    url VARCHAR(500) DEFAULT ''
);

CREATE TABLE IF NOT EXISTS learning_roadmaps (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    target_career_role VARCHAR(150) NOT NULL,
    title VARCHAR(200) NOT NULL,
    completion_percentage NUMERIC(5,2) NOT NULL DEFAULT 0,
    ai_summary TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS roadmap_tasks (
    id SERIAL PRIMARY KEY,
    roadmap_id INTEGER NOT NULL REFERENCES learning_roadmaps(id) ON DELETE CASCADE,
    resource_id INTEGER REFERENCES learning_resources(id) ON DELETE SET NULL,
    skill_name VARCHAR(120) NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT DEFAULT '',
    priority VARCHAR(32) NOT NULL DEFAULT 'High',
    estimated_weeks INTEGER NOT NULL DEFAULT 2,
    progress_percentage INTEGER NOT NULL DEFAULT 0 CHECK (progress_percentage BETWEEN 0 AND 100),
    status VARCHAR(32) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'in_progress', 'completed')),
    order_index INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS progress_tracking (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    overall_skill_score NUMERIC(5,2) NOT NULL DEFAULT 0,
    roadmap_completion NUMERIC(5,2) NOT NULL DEFAULT 0,
    completed_assessments INTEGER NOT NULL DEFAULT 0,
    skills_mastered INTEGER NOT NULL DEFAULT 0,
    note TEXT DEFAULT '',
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS reports (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    report_type VARCHAR(64) NOT NULL DEFAULT 'comprehensive',
    title VARCHAR(200) NOT NULL,
    content_markdown TEXT NOT NULL,
    metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ai_logs (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    agent_name VARCHAR(100) NOT NULL,
    action VARCHAR(120) NOT NULL,
    output_summary TEXT NOT NULL DEFAULT '',
    latency_ms INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(32) NOT NULL DEFAULT 'success',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
