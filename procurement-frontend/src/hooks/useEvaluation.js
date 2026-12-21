
import { useState, useCallback } from "react";
import {
  getSessionComparison,
  evaluateSession,
} from "../api/evaluationApi";

function useEvaluation() {
  const [comparison, setComparison] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [error, setError] = useState(null);

  const fetchComparison = useCallback(async (sessionId) => {
    if (!sessionId) return;

    setIsLoading(true);
    setError(null);

    try {
      const data = await getSessionComparison(sessionId);
      setComparison(data);
      return data;
    } catch (err) {
      console.error("Evaluation API error:", err);

      setError(
        err.response?.data?.detail ||
          "Failed to fetch evaluation results."
      );

      setComparison(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const runEvaluation = useCallback(async (sessionId) => {
    if (!sessionId) return;

    setIsEvaluating(true);
    setError(null);

    try {
      await evaluateSession(sessionId);

      const data = await getSessionComparison(sessionId);
      setComparison(data);

      return data;
    } catch (err) {
      console.error("Vendor evaluation error:", err);

      setError(
        err.response?.data?.detail ||
          "Failed to evaluate vendors."
      );

      throw err;
    } finally {
      setIsEvaluating(false);
    }
  }, []);

  return {
    comparison,
    isLoading,
    isEvaluating,
    error,
    fetchComparison,
    runEvaluation,
  };
}

export default useEvaluation;
