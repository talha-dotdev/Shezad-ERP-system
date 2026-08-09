import { useAuth } from "../../../context/AuthContext.jsx";
import SearchBox from "../../../components/common/SearchBox.jsx";
import NotificationBell from "../../../components/common/NotificationBell.jsx";
import ThemeToggle from "../../../components/common/ThemeToggle.jsx";
import UserMenu from "../../../components/common/UserMenu.jsx";
import { formatDate } from "../../../utils/formatCurrency.js";
import { alerts } from "../data/dashboardMockData.js";
import "./DashboardHeader.css";

export default function DashboardHeader() {
  const { user } = useAuth();
  const firstName = user?.full_name?.split(" ")[0];

  return (
    <div className="dashboard-header">
      <div className="dashboard-header__welcome">
        <p className="dashboard-header__eyebrow">Shezad Enterprise</p>
        <h1 className="dashboard-header__greeting">
          Welcome back{firstName ? `, ${firstName}` : ""}
        </h1>
        <p className="dashboard-header__date">
          {formatDate(new Date(), { weekday: "long", day: "numeric", month: "long", year: "numeric" })}
          {" · "}Here&rsquo;s today&rsquo;s business summary
        </p>
      </div>

      <div className="dashboard-header__actions">
        <SearchBox placeholder="Search materials, parties, invoices..." />
        <NotificationBell items={alerts} />
        <ThemeToggle />
        <UserMenu />
      </div>
    </div>
  );
}
