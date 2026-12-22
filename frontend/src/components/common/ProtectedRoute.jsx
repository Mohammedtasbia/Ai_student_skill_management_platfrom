import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

export function ProtectedRoute({ allowedRoles }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-navy-950 text-cyan-300">
        <div className="animate-pulse text-sm font-medium tracking-wide">
          Loading SkillVista AI...
        </div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return (
      <Navigate
        to={user.role === "admin" || user.role === "teacher" ? "/admin" : "/dashboard"}
        replace
      />
    );
  }

  return <Outlet />;
}
