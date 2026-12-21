
import { useState, useCallback } from "react";

import {
  uploadDocument,
  getSessionDocuments,
  processDocument,
  identifyDocumentVendor,
  confirmDocumentVendor,
  extractVendorData,
  normalizeDocument,
  getDocumentVendorData,
} from "../api/documentApi";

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

function useDocuments() {
  const [documents, setDocuments] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchDocuments = useCallback(async (sessionId) => {
    if (!sessionId) return;

    setIsLoading(true);
    setError(null);

    try {
      const data = await getSessionDocuments(sessionId);
      setDocuments(data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setIsLoading(false);
    }
  }, []);

  const addDocument = async ({
    sessionId,
    documentType,
    file,
    vendorId,
  }) => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await uploadDocument({
        sessionId,
        documentType,
        file,
        vendorId,
      });

      setDocuments((prev) => [data, ...prev]);

      return data;
    } catch (err) {
      setError(getErrorMessage(err));
      throw err;
    } finally {
      setIsLoading(false);
    }
  };

  const processUploadedDocument = async (documentId) => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await processDocument(documentId);

      setDocuments((prev) =>
        prev.map((document) =>
          document.id === documentId
            ? { ...document, ...data }
            : document
        )
      );

      return data;
    } catch (err) {
      setError(getErrorMessage(err));
      throw err;
    } finally {
      setIsLoading(false);
    }
  };

  const identifyVendor = async (documentId) => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await identifyDocumentVendor(documentId);

      setDocuments((prev) =>
        prev.map((document) =>
          document.id === documentId
            ? { ...document, ...data }
            : document
        )
      );

      return data;
    } catch (err) {
      setError(getErrorMessage(err));
      throw err;
    } finally {
      setIsLoading(false);
    }
  };

  const confirmVendor = async (documentId, vendorName) => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await confirmDocumentVendor(
        documentId,
        vendorName
      );

      setDocuments((prev) =>
        prev.map((document) =>
          document.id === documentId
            ? { ...document, ...data }
            : document
        )
      );

      return data;
    } catch (err) {
      setError(getErrorMessage(err));
      throw err;
    } finally {
      setIsLoading(false);
    }
  };

  const extractDocumentVendorData = async (documentId) => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await extractVendorData(documentId);

      return data;
    } catch (err) {
      setError(getErrorMessage(err));
      throw err;
    } finally {
      setIsLoading(false);
    }
  };

  const normalizeVendorData = async (documentId) => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await normalizeDocument(documentId);

      return data;
    } catch (err) {
      setError(getErrorMessage(err));
      throw err;
    } finally {
      setIsLoading(false);
    }
  };

  const fetchDocumentVendorData = async (documentId) => {
  try {
    const data = await getDocumentVendorData(documentId);
    return data;
  } catch (err) {
    setError(getErrorMessage(err));
    throw err;
  }
};

  return {
    documents,
    isLoading,
    error,
    fetchDocuments,
    addDocument,
    processUploadedDocument,
    identifyVendor,
    confirmVendor,
    extractDocumentVendorData,
    normalizeVendorData,
    fetchDocumentVendorData,
};
}

export default useDocuments;
