import { Navigate, Outlet } from "react-router-dom";
import { getCurrentUser, isAuthenticated } from "../utils/authStorage";

function ProtectedRoute({ allowedRoles = [] }) {
  const user = getCurrentUser();

  if (!isAuthenticated()) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles.length > 0 && !allowedRoles.includes(user?.role)) {
    return <Navigate to="/unauthorized" replace />;
  }

  return <Outlet />;
}

export default ProtectedRoute;