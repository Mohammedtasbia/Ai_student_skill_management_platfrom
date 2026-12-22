import axios from "axios";

const http = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "",
  timeout: 15000,
  headers: { "Content-Type": "application/json" },
});

http.interceptors.request.use((config) => {
  const token = localStorage.getItem("skillsync_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

http.interceptors.response.use(
  (res) => res,
  (err) => {
    const status = err?.response?.status;
    const detail = err?.response?.data?.detail;
    if (err.code === "ECONNABORTED") {
      return Promise.reject(
        new Error("Server request timed out. Please ensure the FastAPI backend on port 8000 is running.")
      );
    }
    if (status >= 500 && !detail) {
      return Promise.reject(
        new Error("Cannot reach the FastAPI backend on port 8000. Ensure uvicorn is running.")
      );
    }
    return Promise.reject(new Error(detail || err.message || "Request failed"));
  }
);

export const api = {
  // Module 1: Auth
  register: (payload) => http.post("/api/auth/register", payload).then((r) => r.data),
  login: (payload) => http.post("/api/auth/login", payload).then((r) => r.data),
  forgotPassword: (email) => http.post("/api/auth/forgot-password", { email }).then((r) => r.data),
  me: () => http.get("/api/auth/me").then((r) => r.data),

  // Module 2 & 6: Profile & Dashboard
  getDashboard: () => http.get("/api/student/dashboard").then((r) => r.data),
  getProfile: () => http.get("/api/student/profile").then((r) => r.data),
  updateProfile: (payload) => http.put("/api/student/profile", payload).then((r) => r.data),

  // Skills & Assessments
  getSkillCatalog: () => http.get("/api/skills/catalog").then((r) => r.data),
  getMySkills: () => http.get("/api/skills/me").then((r) => r.data),
  addMySkill: (payload) => http.post("/api/skills/me", payload).then((r) => r.data),
  updateMySkill: (id, payload) => http.put(`/api/skills/me/${id}`, payload).then((r) => r.data),
  deleteMySkill: (id) => http.delete(`/api/skills/me/${id}`),

  getAssessments: () => http.get("/api/assessments").then((r) => r.data),
  getAssessmentDetail: (id) => http.get(`/api/assessments/${id}`).then((r) => r.data),
  submitAssessment: (id, answers) =>
    http.post(`/api/assessments/${id}/submit`, { answers }).then((r) => r.data),
  getMyAssessmentResults: () => http.get("/api/assessments/results/me").then((r) => r.data),

  // Module 3, 4, 5 & Roadmap: LangGraph Agents
  runAgents: (target_career_role) =>
    http.post("/api/agents/run", target_career_role ? { target_career_role } : {}).then((r) => r.data),
  getSkillAnalysis: () => http.get("/api/agents/skill-analysis").then((r) => r.data),
  getSkillGaps: () => http.get("/api/agents/skill-gaps").then((r) => r.data),
  getCareerRolesCatalog: () => http.get("/api/agents/career-roles").then((r) => r.data),
  getCareerRecommendations: () => http.get("/api/agents/careers").then((r) => r.data),
  getRoadmap: () => http.get("/api/agents/roadmap").then((r) => r.data),
  updateRoadmapTask: (taskId, progress_percentage) =>
    http.patch(`/api/agents/roadmap/tasks/${taskId}`, { progress_percentage }).then((r) => r.data),
  getAgentLogs: () => http.get("/api/agents/logs").then((r) => r.data),

  // Module 8: Reports & PDF
  getReports: () => http.get("/api/reports").then((r) => r.data),
  generateReport: (report_type) =>
    http.post("/api/reports/generate", { report_type }).then((r) => r.data),
  downloadReportPdf: async (reportId) => {
    const res = await http.get(`/api/reports/${reportId}/pdf`, { responseType: "blob" });
    const url = window.URL.createObjectURL(new Blob([res.data], { type: "application/pdf" }));
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", `skillsync_report_${reportId}.pdf`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },

  // Module 7: Admin
  getAdminAnalytics: () => http.get("/api/admin/analytics").then((r) => r.data),
  getAdminStudents: () => http.get("/api/admin/students").then((r) => r.data),
  toggleStudentActive: (id) => http.patch(`/api/admin/students/${id}/toggle-active`).then((r) => r.data),
  createAdminSkill: (payload) => http.post("/api/admin/skills", payload).then((r) => r.data),
  deleteAdminSkill: (id) => http.delete(`/api/admin/skills/${id}`),
  getAdminCareerRoles: () => http.get("/api/admin/career-roles").then((r) => r.data),
  createAdminCareerRole: (payload) => http.post("/api/admin/career-roles", payload).then((r) => r.data),
  upsertCareerRequiredSkill: (roleId, payload) =>
    http.post(`/api/admin/career-roles/${roleId}/required-skills`, payload).then((r) => r.data),
  createAdminAssessment: (payload) => http.post("/api/admin/assessments", payload).then((r) => r.data),
  addAdminQuestion: (assessmentId, payload) =>
    http.post(`/api/admin/assessments/${assessmentId}/questions`, payload).then((r) => r.data),
  getAdminResources: () => http.get("/api/admin/resources").then((r) => r.data),
  createAdminResource: (payload) => http.post("/api/admin/resources", payload).then((r) => r.data),
  getAdminReports: () => http.get("/api/admin/reports").then((r) => r.data),
  getAdminAILogs: () => http.get("/api/admin/ai-logs").then((r) => r.data),
};
