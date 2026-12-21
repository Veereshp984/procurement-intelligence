
import { useState, useEffect } from "react";
import { Routes, Route, Navigate } from "react-router-dom";

import DashboardLayout from "./ui/layouts/DashboardLayout";
import DocumentUploadModal from "./ui/components/DocumentUploadModal";
import CreateSessionModal from "./ui/components/CreateSessionModal";

import Overview from "./ui/pages/Overview";
import Requirements from "./ui/pages/Requirements";
import VendorDocuments from "./ui/pages/VendorDocuments";
import Evaluation from "./ui/pages/Evaluation";
import Comparison from "./ui/pages/Comparison";
import AIAssistant from "./ui/pages/AIAssistant";

import useEvaluation from "./hooks/useEvaluation";
import useDocuments from "./hooks/useDocuments";
import useSessions from "./hooks/useSessions";

function App() {
  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const [isCreateSessionOpen, setIsCreateSessionOpen] = useState(false);

  const {
    sessions,
    selectedSessionId,
    setSelectedSessionId,
    isCreating,
    fetchSessions,
    addSession,
  } = useSessions();

  const {
    comparison,
    isLoading: isEvaluationLoading,
    isEvaluating,
    error: evaluationError,
    fetchComparison,
    runEvaluation,
  } = useEvaluation();

  const {
    documents,
    isLoading: isDocumentsLoading,
    error: documentsError,
    fetchDocuments,
    processUploadedDocument,
    identifyVendor,
    confirmVendor,
    extractDocumentVendorData,
    normalizeVendorData,
    fetchDocumentVendorData,
  } = useDocuments();

  useEffect(() => {
    const loadSessions = async () => {
      const data = await fetchSessions();

      if (data.length > 0) {
        const existingSession = data.find(
          (session) => session.id === 10
        );

        setSelectedSessionId(
          existingSession ? existingSession.id : data[0].id
        );
      }
    };

    loadSessions();
  }, [fetchSessions, setSelectedSessionId]);

  useEffect(() => {
    if (!selectedSessionId) return;

    fetchComparison(selectedSessionId);
    fetchDocuments(selectedSessionId);
  }, [
    selectedSessionId,
    fetchComparison,
    fetchDocuments,
  ]);

  const handleUploadSuccess = () => {
    if (!selectedSessionId) return;

    fetchDocuments(selectedSessionId);
    fetchComparison(selectedSessionId);
  };

  const sessionId = selectedSessionId;

  return (
    <>
      <Routes>
        <Route
          element={
            <DashboardLayout
              onUploadClick={() => setIsUploadOpen(true)}
              sessions={sessions}
              selectedSessionId={selectedSessionId}
              onSessionChange={setSelectedSessionId}
              onCreateSession={() => setIsCreateSessionOpen(true)}
              isCreatingSession={isCreating}
            />
          }
        >
          <Route
            path="/"
            element={
              <Overview
                comparison={comparison}
                isLoading={isEvaluationLoading}
                sessionId={sessionId}
                setSessionId={setSelectedSessionId}
              />
            }
          />

          <Route
            path="/requirements"
            element={<Requirements sessionId={sessionId} />}
          />

          <Route
            path="/documents"
            element={
              <VendorDocuments
                documents={documents}
                onProcess={processUploadedDocument}
                onIdentify={identifyVendor}
                onConfirm={confirmVendor}
                onExtract={extractDocumentVendorData}
                onNormalize={normalizeVendorData}
                onFetch={fetchDocumentVendorData}
                isLoading={isDocumentsLoading}
                error={documentsError}
              />
            }
          />

          <Route
            path="/evaluation"
            element={
              <Evaluation
                comparison={comparison}
                sessionId={sessionId}
                runEvaluation={runEvaluation}
                isEvaluating={isEvaluating}
                isLoading={isEvaluationLoading}
                error={evaluationError}
              />
            }
          />

          <Route
            path="/comparison"
            element={
              <Comparison
                comparison={comparison}
                isLoading={isEvaluationLoading}
                error={evaluationError}
              />
            }
          />

          <Route
            path="/assistant"
            element={<AIAssistant sessionId={sessionId} />}
          />

          <Route
            path="*"
            element={<Navigate to="/" replace />}
          />
        </Route>
      </Routes>

      <DocumentUploadModal
        isOpen={isUploadOpen}
        onClose={() => setIsUploadOpen(false)}
        sessionId={sessionId}
        onUploadSuccess={handleUploadSuccess}
      />

      <CreateSessionModal
        isOpen={isCreateSessionOpen}
        onClose={() => setIsCreateSessionOpen(false)}
        onCreate={addSession}
        isCreating={isCreating}
      />
    </>
  );
}

export default App;
