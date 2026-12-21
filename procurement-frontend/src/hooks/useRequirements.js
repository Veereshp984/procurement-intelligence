
import { useState, useCallback } from "react";

import {
  uploadRequirementDocument,
  extractRequirements,
  saveRequirements,
  getSessionRequirements,
} from "../api/requirementApi";

function getErrorMessage(err) {
  const detail = err.response?.data?.detail;

  if (typeof detail === "string") {
    return detail;
  }

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join(", ");
  }

  return err.message || "Something went wrong.";
}

function useRequirements() {
  const [requirements, setRequirements] = useState([]);
  const [extractedData, setExtractedData] = useState(null);
  const [uploadedFile, setUploadedFile] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const uploadRFQ = async (sessionId, file) => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await uploadRequirementDocument(
        sessionId,
        file
      );

      setUploadedFile(data);

      return data;
    } catch (err) {
      setError(getErrorMessage(err));
      throw err;
    } finally {
      setIsLoading(false);
    }
  };

  const extractRFQRequirements = async (sessionId) => {
    if (!uploadedFile?.stored_filename) {
      throw new Error("Please upload an RFQ document first.");
    }

    setIsLoading(true);
    setError(null);

    try {
      const data = await extractRequirements(
        sessionId,
        uploadedFile.stored_filename
      );

      setExtractedData(data);

      return data;
    } catch (err) {
      setError(getErrorMessage(err));
      throw err;
    } finally {
      setIsLoading(false);
    }
  };

  const saveRFQRequirements = async (
    sessionId,
    requirementList
  ) => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await saveRequirements(
        sessionId,
        requirementList
      );

      setRequirements(data);

      return data;
    } catch (err) {
      setError(getErrorMessage(err));
      throw err;
    } finally {
      setIsLoading(false);
    }
  };

  const fetchRequirements = useCallback(async (sessionId) => {
    if (!sessionId) return;

    setIsLoading(true);
    setError(null);

    try {
      const data = await getSessionRequirements(sessionId);

      setRequirements(data);

      return data;
    } catch (err) {
      setError(getErrorMessage(err));
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, []);

  return {
    requirements,
    extractedData,
    uploadedFile,
    isLoading,
    error,
    uploadRFQ,
    extractRFQRequirements,
    saveRFQRequirements,
    fetchRequirements,
  };
}

export default useRequirements;
