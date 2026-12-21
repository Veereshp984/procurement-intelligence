
import { useState, useCallback } from "react";
import {
  createSession as createSessionApi,
  getSessions,
  updateSession as updateSessionApi,
  deleteSession as deleteSessionApi,
} from "../api/sessionApi";

function useSessions() {
  const [sessions, setSessions] = useState([]);
  const [selectedSessionId, setSelectedSessionId] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isCreating, setIsCreating] = useState(false);
  const [error, setError] = useState(null);

  const fetchSessions = useCallback(async () => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await getSessions();
      setSessions(data);

      return data;
    } catch (err) {
      setError(
        err.response?.data?.detail || "Failed to fetch procurement sessions"
      );
      return [];
    } finally {
      setIsLoading(false);
    }
  }, []);

  const addSession = useCallback(async (sessionData) => {
    setIsCreating(true);
    setError(null);

    try {
      const response = await createSessionApi(sessionData);
      const newSession = response;

      setSessions((prev) => [newSession, ...prev]);
      setSelectedSessionId(newSession.id);

      return newSession;
    } catch (err) {
      setError(
        err.response?.data?.detail || "Failed to create procurement session"
      );
      throw err;
    } finally {
      setIsCreating(false);
    }
  }, []);

  const editSession = useCallback(async (sessionId, sessionData) => {
    setError(null);

    try {
      const updatedSession = await updateSessionApi(
        sessionId,
        sessionData
      );

      setSessions((prev) =>
        prev.map((session) =>
          session.id === sessionId ? updatedSession : session
        )
      );

      return updatedSession;
    } catch (err) {
      setError(
        err.response?.data?.detail || "Failed to update procurement session"
      );
      throw err;
    }
  }, []);

  const removeSession = useCallback(async (sessionId) => {
    setError(null);

    try {
      await deleteSessionApi(sessionId);

      setSessions((prev) =>
        prev.filter((session) => session.id !== sessionId)
      );

      setSelectedSessionId((current) =>
        current === sessionId ? null : current
      );
    } catch (err) {
      setError(
        err.response?.data?.detail || "Failed to delete procurement session"
      );
      throw err;
    }
  }, []);

  return {
    sessions,
    selectedSessionId,
    setSelectedSessionId,
    isLoading,
    isCreating,
    error,
    fetchSessions,
    addSession,
    editSession,
    removeSession,
  };
}

export default useSessions;
