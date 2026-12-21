
import { Outlet } from "react-router-dom";

import Sidebar from "../components/Sidebar";
import Header from "../components/Header";

function DashboardLayout({
  onUploadClick,
  sessions,
  selectedSessionId,
  onSessionChange,
  onCreateSession,
  isCreatingSession,
}) {
  return (
    <div className="flex min-h-screen bg-gray-50">
      <Sidebar />

      <div className="flex min-w-0 flex-1 flex-col">
        <Header
          onUploadClick={onUploadClick}
          sessions={sessions}
          selectedSessionId={selectedSessionId}
          onSessionChange={onSessionChange}
          onCreateSession={onCreateSession}
          isCreatingSession={isCreatingSession}
        />

        <main className="flex-1 p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export default DashboardLayout;
