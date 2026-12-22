import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ErrorBoundary } from "./components/common/ErrorBoundary";
import { ProtectedRoute } from "./components/common/ProtectedRoute";
import { AppShell } from "./components/layout/AppShell";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { AdminAnalytics } from "./pages/admin/AdminAnalytics";
import { AdminDashboard } from "./pages/admin/AdminDashboard";
import { AssessmentManagement } from "./pages/admin/AssessmentManagement";
import { CareerManagement } from "./pages/admin/CareerManagement";
import { CertificateManagement } from "./pages/admin/CertificateManagement";
import { ResourceManagement } from "./pages/admin/ResourceManagement";
import { SkillManagement } from "./pages/admin/SkillManagement";
import { StudentManagement } from "./pages/admin/StudentManagement";
import { ForgotPasswordPage } from "./pages/auth/ForgotPasswordPage";
import { LoginPage } from "./pages/auth/LoginPage";
import { RegisterPage } from "./pages/auth/RegisterPage";
import { CertificateVerifyPage } from "./pages/public/CertificateVerifyPage";
import { AccountabilityCenter } from "./pages/student/AccountabilityCenter";
import { CareerRecommendations } from "./pages/student/CareerRecommendations";
import { CertificationsModule } from "./pages/student/CertificationsModule";
import { LearningResourceCenter } from "./pages/student/LearningResourceCenter";
import { LearningRoadmap } from "./pages/student/LearningRoadmap";
import { ProgressTracking } from "./pages/student/ProgressTracking";
import { ResumeModule } from "./pages/student/ResumeModule";
import { SkillAnalysis } from "./pages/student/SkillAnalysis";
import { SkillAssessment } from "./pages/student/SkillAssessment";
import { SkillGapAnalysis } from "./pages/student/SkillGapAnalysis";
import { StudentDashboard } from "./pages/student/StudentDashboard";
import { StudentProfile } from "./pages/student/StudentProfile";
import { StudentReports } from "./pages/student/StudentReports";

function HomeRedirect() {
  const { user, loading } = useAuth();
  if (loading) return null;
  if (!user) return <Navigate to="/login" replace />;
  return <Navigate to={user.role === "admin" ? "/admin" : "/dashboard"} replace />;
}

export default function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomeRedirect />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/verify" element={<CertificateVerifyPage />} />
          <Route path="/verify/:certificateId" element={<CertificateVerifyPage />} />

          {/* Student Portal */}
          <Route element={<ProtectedRoute allowedRoles={["student"]} />}>
            <Route element={<AppShell />}>
              <Route path="/dashboard" element={<StudentDashboard />} />
              <Route path="/profile" element={<StudentProfile />} />
              <Route path="/resume" element={<ResumeModule />} />
              <Route path="/certifications" element={<CertificationsModule />} />
              <Route path="/assessments" element={<SkillAssessment />} />
              <Route path="/skill-analysis" element={<SkillAnalysis />} />
              <Route path="/skill-gaps" element={<SkillGapAnalysis />} />
              <Route path="/careers" element={<CareerRecommendations />} />
              <Route path="/roadmap" element={<LearningRoadmap />} />
              <Route path="/resources" element={<LearningResourceCenter initialTab="pdfs" />} />
              <Route path="/offline-library" element={<LearningResourceCenter initialTab="offline" />} />
              <Route path="/accountability" element={<AccountabilityCenter />} />
              <Route path="/progress" element={<ProgressTracking />} />
              <Route path="/reports" element={<StudentReports />} />
            </Route>
          </Route>

          {/* Admin & Teacher Portal */}
          <Route element={<ProtectedRoute allowedRoles={["admin", "teacher"]} />}>
            <Route element={<AppShell />}>
              <Route path="/admin" element={<AdminDashboard />} />
              <Route path="/admin/students" element={<StudentManagement />} />
              <Route path="/admin/skills" element={<SkillManagement />} />
              <Route path="/admin/assessments" element={<AssessmentManagement />} />
              <Route path="/admin/certificates" element={<CertificateManagement />} />
              <Route path="/admin/careers" element={<CareerManagement />} />
              <Route path="/admin/resources" element={<ResourceManagement />} />
              <Route path="/admin/analytics" element={<AdminAnalytics />} />
            </Route>
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
    </ErrorBoundary>
  );
}
