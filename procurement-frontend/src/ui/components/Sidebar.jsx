
import {
  House,
  FileText,
  Users,
  ClipboardCheck,
  Folder,
  MessageCircle,
} from "lucide-react";

import { NavLink } from "react-router-dom";

const navigationItems = [
  { label: "Overview", path: "/", icon: House },
  { label: "Buyer Requirements", path: "/requirements", icon: FileText },
  { label: "Vendor Documents", path: "/documents", icon: Folder },
  { label: "Evaluation", path: "/evaluation", icon: ClipboardCheck },
  { label: "Vendor Comparison", path: "/comparison", icon: Users },
  { label: "AI Assistant", path: "/assistant", icon: MessageCircle },
];

function Sidebar() {
  return (
    <aside className="hidden md:block w-64 min-h-screen border-r border-gray-200 bg-white p-5 shrink-0">

      <h1 className="text-xl font-bold text-gray-900 mb-10">
        Procurement
        <br />
        Intelligence
      </h1>

      <nav className="space-y-2">
        {navigationItems.map((item) => {
          const Icon = item.icon;

          return (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === "/"}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-4 py-3 transition-colors ${
                  isActive
                    ? "bg-blue-50 text-blue-700 font-semibold"
                    : "text-gray-600 hover:bg-gray-100"
                }`
              }
            >
              <Icon size={20} />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

    </aside>
  );
}

export default Sidebar;
