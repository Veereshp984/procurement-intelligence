
import axiosInstance from "./axiosInstance";

// Upload document
export const uploadDocument = async ({
  sessionId,
  documentType,
  file,
  vendorId,
}) => {
  const formData = new FormData();

  formData.append("document_type", documentType);
  formData.append("file", file);

  if (vendorId != null) {
    formData.append("vendor_id", String(vendorId));
  }

  const response = await axiosInstance.post(
    `/api/sessions/${sessionId}/documents`,
    formData
  );

  return response.data;
};

// Get session documents
export const getSessionDocuments = async (sessionId) => {
  const response = await axiosInstance.get(
    `/api/sessions/${sessionId}/documents`
  );

  return response.data;
};

// Process document
export const processDocument = async (documentId) => {
  const response = await axiosInstance.post(
    `/api/documents/${documentId}/process`
  );

  return response.data;
};

// Identify vendor
export const identifyDocumentVendor = async (documentId) => {
  const response = await axiosInstance.post(
    `/api/documents/${documentId}/identify-vendor`
  );

  return response.data;
};

// Confirm vendor
export const confirmDocumentVendor = async (
  documentId,
  vendorName
) => {
  const response = await axiosInstance.post(
    `/api/documents/${documentId}/confirm-vendor`,
    {
      vendor_name: vendorName,
    }
  );

  return response.data;
};

// Extract vendor data
export const extractVendorData = async (documentId) => {
  const response = await axiosInstance.post(
    `/api/documents/${documentId}/extract-vendor-data`
  );

  return response.data;
};

// Normalize document data
export const normalizeDocument = async (documentId) => {
  const response = await axiosInstance.post(
    `/api/documents/${documentId}/normalize`
  );

  return response.data;
};



export const getDocumentVendorData = async (documentId) => {
  const response = await axiosInstance.get(
    `/api/documents/${documentId}/vendor-data`
  );

  return response.data;
};
