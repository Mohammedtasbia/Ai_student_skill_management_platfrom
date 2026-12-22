import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import AppLayout from "../components/AppLayout";
import AdminDashboardPage from "../features/admin/AdminDashboardPage";
import SkillAnalysisPage from "../features/analysis/SkillAnalysisPage";
import AssessmentPage from "../features/assessments/AssessmentPage";
import LoginPage from "../features/auth/LoginPage";
import RegisterPage from "../features/auth/RegisterPage";
import CareerRecommendationsPage from "../features/careers/CareerRecommendationsPage";
import StudentDashboardPage from "../features/dashboard/StudentDashboardPage";
import SkillGapPage from "../features/gaps/SkillGapPage";
import StudentProfilePage from "../features/profile/StudentProfilePage";
import ReportsPage from "../features/reports/ReportsPage";
import LearningRoadmapPage from "../features/roadmap/LearningRoadmapPage";
import SkillManagementPage from "../features/skills/SkillManagementPage";
import { AuthProvider, useAuth } from "../hooks/useAuth";

function isProfessorRole(role) {
  return role === "admin" || role === "professor";
}

function ProtectedRoute({ children, role }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-12 text-center text-slate-500">Loading SkillSync AI...</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (role === "admin" && !isProfessorRole(user.role)) {
    return <Navigate to="/dashboard" replace />;
  }
  if (role === "student" && user.role !== "student") {
    return <Navigate to="/admin" replace />;
  }
  return children;
}

function PublicOnlyRoute({ children }) {
  const { user, loading } = useAuth();
  if (loading) return null;
  if (user) return <Navigate to={isProfessorRole(user.role) ? "/admin" : "/dashboard"} replace />;
  return children;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<PublicOnlyRoute><LoginPage /></PublicOnlyRoute>} />
          <Route path="/register" element={<PublicOnlyRoute><RegisterPage /></PublicOnlyRoute>} />

          <Route path="/" element={<ProtectedRoute><AppLayout /></ProtectedRoute>}>
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route path="dashboard" element={<ProtectedRoute role="student"><StudentDashboardPage /></ProtectedRoute>} />
            <Route path="profile" element={<ProtectedRoute role="student"><StudentProfilePage /></ProtectedRoute>} />
            <Route path="skills" element={<ProtectedRoute role="student"><SkillManagementPage /></ProtectedRoute>} />
            <Route path="assessments" element={<ProtectedRoute role="student"><AssessmentPage /></ProtectedRoute>} />
            <Route path="skill-analysis" element={<ProtectedRoute role="student"><SkillAnalysisPage /></ProtectedRoute>} />
            <Route path="skill-gaps" element={<ProtectedRoute role="student"><SkillGapPage /></ProtectedRoute>} />
            <Route path="careers" element={<ProtectedRoute role="student"><CareerRecommendationsPage /></ProtectedRoute>} />
            <Route path="roadmap" element={<ProtectedRoute role="student"><LearningRoadmapPage /></ProtectedRoute>} />
            <Route path="admin" element={<ProtectedRoute role="admin"><AdminDashboardPage /></ProtectedRoute>} />
            <Route path="professor" element={<ProtectedRoute role="admin"><AdminDashboardPage /></ProtectedRoute>} />
            <Route path="reports" element={<ReportsPage />} />
          </Route>

          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
