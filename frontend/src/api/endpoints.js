import axiosClient from "./axiosClient";

export const authApi = {
  register: (data) => axiosClient.post("/auth/register", data),
  login: (data) => axiosClient.post("/auth/login", data),
  forgotPassword: (email) => axiosClient.post("/auth/forgot-password", { email }),
  resetPassword: (token, new_password) =>
    axiosClient.post("/auth/reset-password", { token, new_password }),
  me: () => axiosClient.get("/auth/me"),
};

export const studentApi = {
  getDashboard: () => axiosClient.get("/students/me/dashboard"),
  getProfile: () => axiosClient.get("/students/me/profile"),
  updateProfile: (data) => axiosClient.put("/students/me/profile", data),
  verifyAcademicNo: (academicNo) =>
    axiosClient.post("/students/me/verify-academic-no", { academic_no: academicNo }),
  uploadCertification: (formData) =>
    axiosClient.post("/students/me/certifications/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    }),
  getCertificationFile: (storedFile) =>
    axiosClient.get(`/students/me/certifications/files/${encodeURIComponent(storedFile)}`, {
      responseType: "blob",
    }),
  uploadResume: (formData) =>
    axiosClient.post("/students/me/resume/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    }),
  getResumeFile: () =>
    axiosClient.get("/students/me/resume/file", {
      responseType: "blob",
    }),
  getResumeRecommendations: () => axiosClient.get("/students/me/resume/recommendations"),
  syncResumeToProfile: (data) => axiosClient.post("/students/me/resume/sync", data),
  deleteResume: () => axiosClient.delete("/students/me/resume"),
  addAcademic: (data) => axiosClient.post("/students/me/academics", data),
  deleteAcademic: (id) => axiosClient.delete(`/students/me/academics/${id}`),
  updateSkills: (skills) => axiosClient.put("/students/me/skills", { skills }),
};

export const skillsApi = {
  list: (params) => axiosClient.get("/skills", { params }),
};

export const assessmentApi = {
  list: () => axiosClient.get("/assessments"),
  getDetail: (id, moduleNumber = 1) =>
    axiosClient.get(`/assessments/${id}`, { params: { module_number: moduleNumber } }),
  submit: (id, answers, moduleNumber = 1, proctor = {}) =>
    axiosClient.post(`/assessments/${id}/submit`, {
      answers,
      module_number: moduleNumber,
      ...proctor,
    }),
  downloadCertificate: (id) =>
    axiosClient.get(`/assessments/${id}/certificate`, { responseType: "blob" }),
  myAttempts: () => axiosClient.get("/assessments/attempts/me"),
};

export const certificateApi = {
  verifyPublic: (certificateId) =>
    axiosClient.get(`/certificates/verify/${encodeURIComponent(certificateId)}`),
  verifyPdfPublic: (formData) => axiosClient.post("/certificates/verify-pdf", formData),
  getPublicKey: () => axiosClient.get("/certificates/public-key"),
  listMine: () => axiosClient.get("/certificates/me"),
  downloadById: (certificateId) =>
    axiosClient.get(`/certificates/${encodeURIComponent(certificateId)}/download`, {
      responseType: "blob",
    }),
};

export const careerApi = {
  list: () => axiosClient.get("/careers"),
  recommendations: () => axiosClient.get("/careers/recommendations/me"),
  getGap: (careerId) => axiosClient.get(`/careers/${careerId}/gap`),
};

export const aiApi = {
  analyze: (targetCareerId = null) =>
    axiosClient.post("/ai/analyze", { target_career_id: targetCareerId }),
  latest: () => axiosClient.get("/ai/analysis/latest"),
  history: () => axiosClient.get("/ai/analysis/history"),
};

export const roadmapApi = {
  listMine: () => axiosClient.get("/roadmaps/me"),
  generate: (targetCareerId = null) =>
    axiosClient.post("/roadmaps/generate", { target_career_id: targetCareerId }),
  updateItem: (itemId, data) => axiosClient.patch(`/roadmaps/items/${itemId}`, data),
  openItem: (itemId) => axiosClient.post(`/roadmaps/items/${itemId}/open`),
  listResources: (resourceType = null) =>
    axiosClient.get("/resources", { params: resourceType ? { resource_type: resourceType } : {} }),
  listGoals: () => axiosClient.get("/progress/goals"),
  getProgressOverview: () => axiosClient.get("/progress/overview"),
  createGoal: (data) => axiosClient.post("/progress/goals", data),
  updateGoal: (goalId, data) => axiosClient.patch(`/progress/goals/${goalId}`, data),
  deleteGoal: (goalId) => axiosClient.delete(`/progress/goals/${goalId}`),
  getActivity: () => axiosClient.get("/progress/activity"),
};

export const reportsApi = {
  studentSummary: () => axiosClient.get("/reports/student/summary"),
  exportStudent: (format = "csv") =>
    axiosClient.get("/reports/student/export", {
      params: { format },
      responseType: "blob",
    }),
};

export const adminApi = {
  overview: () => axiosClient.get("/admin/overview"),
  students: () => axiosClient.get("/admin/students"),
  toggleStudentStatus: (userId, isActive) =>
    axiosClient.patch(`/admin/students/${userId}/status`, { is_active: isActive }),
  setStudentAcademicNo: (userId, data) =>
    axiosClient.put(`/admin/students/${userId}/academic-no`, data),
  listRollRegistry: () => axiosClient.get("/admin/roll-registry"),
  addRollRegistry: (data) => axiosClient.post("/admin/roll-registry", data),
  deleteRollRegistry: (entryId) => axiosClient.delete(`/admin/roll-registry/${entryId}`),
  createSkill: (data) => axiosClient.post("/admin/skills", data),
  updateSkill: (id, data) => axiosClient.put(`/admin/skills/${id}`, data),
  deleteSkill: (id) => axiosClient.delete(`/admin/skills/${id}`),
  createAssessment: (data) => axiosClient.post("/admin/assessments", data),
  deleteAssessment: (id) => axiosClient.delete(`/admin/assessments/${id}`),
  createCareer: (data) => axiosClient.post("/admin/careers", data),
  updateCareer: (id, data) => axiosClient.put(`/admin/careers/${id}`, data),
  deleteCareer: (id) => axiosClient.delete(`/admin/careers/${id}`),
  createResource: (data) => axiosClient.post("/admin/resources", data),
  updateResource: (id, data) => axiosClient.put(`/admin/resources/${id}`, data),
  deleteResource: (id) => axiosClient.delete(`/admin/resources/${id}`),
  analytics: () => axiosClient.get("/admin/analytics"),
  exportAnalytics: (format = "csv") =>
    axiosClient.get("/admin/analytics/export", {
      params: { format },
      responseType: "blob",
    }),
  listCertificates: () => axiosClient.get("/admin/certificates"),
  revokeCertificate: (certificateId, reason) =>
    axiosClient.post(`/admin/certificates/${encodeURIComponent(certificateId)}/revoke`, {
      reason,
    }),
  getCertificateAudit: (certificateId) =>
    axiosClient.get(`/admin/certificates/${encodeURIComponent(certificateId)}/audit`),
};

export const accountabilityApi = {
  getDashboard: () => axiosClient.get("/accountability/dashboard"),
  saveSchedule: (data) => axiosClient.post("/accountability/schedules", data),
  syncFromRoadmap: () => axiosClient.post("/accountability/schedules/sync-from-roadmap"),
  createActivity: (data) => axiosClient.post("/accountability/activities", data),
  updateActivity: (activityId, data) =>
    axiosClient.patch(`/accountability/activities/${activityId}`, data),
  completeActivity: (activityId, data = {}) =>
    axiosClient.post(`/accountability/activities/${activityId}/complete`, data),
  deleteActivity: (activityId) => axiosClient.delete(`/accountability/activities/${activityId}`),
  listNotifications: () => axiosClient.get("/accountability/notifications"),
  markNotificationRead: (notificationId) =>
    axiosClient.patch(`/accountability/notifications/${notificationId}/read`),
  markAllNotificationsRead: () => axiosClient.post("/accountability/notifications/read-all"),
  getPreferences: () => axiosClient.get("/accountability/preferences"),
  updatePreferences: (data) => axiosClient.put("/accountability/preferences", data),
  runReminders: () => axiosClient.post("/accountability/reminders/run"),
  listReports: () => axiosClient.get("/accountability/reports"),
  generateRecovery: (data) => axiosClient.post("/accountability/recovery/generate", data),
  respondRecovery: (planId, data) =>
    axiosClient.post(`/accountability/recovery/${planId}/respond`, data),
};

export const studyMaterialApi = {
  list: (params = {}) => axiosClient.get("/study-materials", { params }),
  get: (id) => axiosClient.get(`/study-materials/${id}`),
  listCategories: () => axiosClient.get("/study-materials/categories"),
  createCategory: (data) => axiosClient.post("/study-materials/categories", data),
  listSubjects: () => axiosClient.get("/study-materials/subjects"),
  createSubject: (data) => axiosClient.post("/study-materials/subjects", data),
  myDownloads: () => axiosClient.get("/study-materials/downloads/me"),
  statsOverview: () => axiosClient.get("/study-materials/stats/overview"),
  upload: (formData) =>
    axiosClient.post("/study-materials", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    }),
  update: (id, data) => axiosClient.patch(`/study-materials/${id}`, data),
  publish: (id, isPublished) =>
    axiosClient.post(`/study-materials/${id}/publish`, { is_published: isPublished }),
  replaceFiles: (id, formData) =>
    axiosClient.put(`/study-materials/${id}/replace`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
    }),
  remove: (id) => axiosClient.delete(`/study-materials/${id}`),
  fetchPreviewBlob: (id) =>
    axiosClient.get(`/study-materials/${id}/preview`, { responseType: "blob" }),
  downloadBlob: (id, mode = "download") =>
    axiosClient.get(`/study-materials/${id}/download`, {
      params: { mode },
      responseType: "blob",
    }),
  fetchThumbnailBlob: (id) =>
    axiosClient.get(`/study-materials/${id}/thumbnail`, { responseType: "blob" }),
};
