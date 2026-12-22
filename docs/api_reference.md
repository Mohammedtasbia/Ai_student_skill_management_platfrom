# API Reference (Prefix: `/api/v1`)

## Authentication
- `POST /auth/register` — Register a new student account (returns access & refresh JWTs)
- `POST /auth/login` — Login with email & password
- `POST /auth/refresh` — Rotate JWT access/refresh pair
- `GET /auth/me` — Current user identity & role

## Student Module
- `GET /students/me/dashboard` — Aggregated KPIs, skill radar data, career matches, roadmap preview, recent activity
- `GET /students/me/profile` & `PUT /students/me/profile` — Profile & career preferences
- `POST /students/me/academics` & `DELETE /students/me/academics/{record_id}` — Academic courses
- `PUT /students/me/skills` — Bulk update self-assessed skill ratings

## Skills & Assessments
- `GET /skills` — Active skill taxonomy
- `GET /assessments`, `GET /assessments/{id}`, `POST /assessments/{id}/submit`, `GET /assessments/attempts/me`

## AI, Careers, Roadmaps & Reports
- `POST /ai/analyze`, `GET /ai/analysis/latest`, `GET /ai/analysis/history`
- `GET /careers`, `GET /careers/recommendations/me`, `GET /careers/{id}/gap`
- `GET /resources`, `GET /roadmaps/me`, `POST /roadmaps/generate`, `PATCH /roadmaps/items/{id}`
- `GET /progress/goals`, `POST /progress/goals`, `PATCH /progress/goals/{id}`, `GET /progress/activity`
- `GET /reports/student/summary`, `GET /reports/student/export?format=csv|json`

## Admin Module (`role=admin` required)
- `GET /admin/overview`, `GET /admin/students`, `PATCH /admin/students/{user_id}/status`
- `POST/PUT/DELETE /admin/skills`, `POST/DELETE /admin/assessments`, `POST/PUT/DELETE /admin/careers`, `POST/PUT/DELETE /admin/resources`
- `GET /admin/analytics`, `GET /admin/analytics/export?format=csv|json`
