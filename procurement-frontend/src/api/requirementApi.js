
import axiosInstance from "./axiosInstance";

export const uploadRequirementDocument = async (
  sessionId,
  file
) => {
  const formData = new FormData();

  formData.append("file", file);

  const response = await axiosInstance.post(
    `/api/sessions/${sessionId}/requirements/upload`,
    formData
  );

  return response.data;
};

export const extractRequirements = async (
  sessionId,
  storedFilename
) => {
  const response = await axiosInstance.post(
    `/api/sessions/${sessionId}/requirements/extract`,
    {
      stored_filename: storedFilename,
    }
  );

  return response.data;
};

export const saveRequirements = async (
  sessionId,
  requirements
) => {
  const response = await axiosInstance.post(
    `/api/sessions/${sessionId}/requirements/bulk`,
    {
      requirements,
    }
  );

  return response.data;
};

export const getSessionRequirements = async (sessionId) => {
  const response = await axiosInstance.get(
    `/api/sessions/${sessionId}/requirements`
  );

  return response.data;
};

export const updateRequirement = async (requirementId, data) => {
  const response = await axiosInstance.patch(
    `/api/requirements/${requirementId}`,
    data
  );

  return response.data;
};

export const deleteRequirement = async (requirementId) => {
  await axiosInstance.delete(
    `/api/requirements/${requirementId}`
  );
};