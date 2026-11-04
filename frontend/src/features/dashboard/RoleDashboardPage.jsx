import { getCurrentUser } from "../../utils/authStorage";
import SuperAdminDashboardPage from "./SuperAdminDashboardPage";
import VerificationOfficerDashboardPage from "./VerificationOfficerDashboardPage";

function RoleDashboardPage() {
  const user = getCurrentUser();

  if (user?.role === "VERIFICATION_OFFICER") {
    return <VerificationOfficerDashboardPage />;
  }

  return <SuperAdminDashboardPage />;
}

export default RoleDashboardPage;
