-- Reference Seed Data for PostgreSQL (Idempotent Python seeder also runs on FastAPI startup)

INSERT INTO skills (name, skill_type, category, description) VALUES
  ('Python', 'technical', 'Programming', 'Core Python programming, OOP, data structures, and scripting'),
  ('Data Science', 'technical', 'Data & Analytics', 'Pandas, NumPy, exploratory data analysis, and statistical inference'),
  ('Machine Learning', 'technical', 'AI & ML', 'Scikit-learn, supervised/unsupervised modeling, and evaluation metrics'),
  ('Deep Learning & GenAI', 'technical', 'AI & ML', 'Neural networks, LLM workflows, LangGraph, and prompt engineering'),
  ('SQL & PostgreSQL', 'technical', 'Databases', 'Relational schema design, indexing, joins, and query optimization'),
  ('FastAPI & REST APIs', 'technical', 'Backend', 'Modern async Python web APIs, Pydantic validation, and JWT security'),
  ('React.js & Tailwind', 'technical', 'Frontend', 'Component architecture, hooks, state management, and responsive UI'),
  ('Cloud & Docker', 'technical', 'Cloud & DevOps', 'Containerization, CI/CD, and cloud deployment fundamentals'),
  ('Communication', 'soft', 'Soft Skills', 'Technical writing, stakeholder presentations, and clear explanations'),
  ('Problem Solving', 'soft', 'Soft Skills', 'Analytical thinking, debugging, and algorithmic decomposition')
ON CONFLICT (name) DO NOTHING;

INSERT INTO career_roles (title, description, industry, avg_salary_range, demand_level, tags) VALUES
  ('Data Scientist', 'Extract actionable insights from complex datasets using statistics, ML, and visualization.', 'Data & AI', '$115,000 - $160,000', 'Very High', '["Data Science","Machine Learning","Python","SQL"]'::jsonb),
  ('AI/ML Engineer', 'Architect, train, and deploy scalable machine learning and multi-agent LLM systems.', 'Artificial Intelligence', '$130,000 - $185,000', 'Very High', '["Machine Learning","Deep Learning & GenAI","Python","Cloud"]'::jsonb),
  ('Full-Stack AI Developer', 'Build end-to-end React web applications integrated with FastAPI backends and AI agents.', 'Software Engineering', '$110,000 - $155,000', 'High', '["React","FastAPI","Python","SQL"]'::jsonb),
  ('Cloud & MLOps Engineer', 'Automate cloud infrastructure, container orchestration, and ML model deployment pipelines.', 'Cloud & DevOps', '$125,000 - $175,000', 'High', '["Cloud & Docker","Python","FastAPI","Machine Learning"]'::jsonb)
ON CONFLICT (title) DO NOTHING;
