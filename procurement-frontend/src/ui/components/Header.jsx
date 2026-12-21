
import { Upload, Plus, FolderOpen } from "lucide-react";

function Header({
  onUploadClick,
  sessions = [],
  selectedSessionId,
  onSessionChange,
  onCreateSession,
}) {
  const activeSession = sessions.find(
    (session) => session.id === selectedSessionId
  );

  return (
    <header className="border-b border-gray-200 bg-white px-6 py-5">
      <div className="flex flex-col gap-5 xl:flex-row xl:items-center xl:justify-between">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <FolderOpen size={20} className="text-blue-600" />

            <h1 className="text-xl font-semibold text-gray-900">
              {activeSession?.title || "Procurement Workspace"}
            </h1>
          </div>

          <p className="mt-1 text-sm text-gray-500">
            Manage requirements, vendor quotations and procurement evaluations.
          </p>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <select
            value={selectedSessionId ?? ""}
            onChange={(e) =>
              onSessionChange(Number(e.target.value))
            }
            disabled={sessions.length === 0}
            className="min-w-0 rounded-lg border border-gray-300 bg-white px-3 py-2.5 text-sm text-gray-700 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100 sm:min-w-52"
          >
            {sessions.length === 0 && (
              <option value="">No procurement sessions</option>
            )}

            {sessions.map((session) => (
              <option key={session.id} value={session.id}>
                {session.title}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={onCreateSession}
            className="flex items-center justify-center gap-2 rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm font-medium text-gray-700 transition hover:bg-gray-50"
          >
            <Plus size={17} />
            New Procurement
          </button>

          <button
            type="button"
            onClick={onUploadClick}
            disabled={!selectedSessionId}
            className="flex items-center justify-center gap-2 rounded-lg bg-gray-900 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-gray-800 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Upload size={17} />
            Upload Document
          </button>
        </div>
      </div>
    </header>
  );
}

export default Header;
