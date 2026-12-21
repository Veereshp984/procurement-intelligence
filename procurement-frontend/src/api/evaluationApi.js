
import axiosInstance from "./axiosInstance";

export const getSessionComparison = async (sessionId) => {
  const response = await axiosInstance.get(
    `/api/sessions/${sessionId}/comparison`
  );

  return response.data;
};

export const evaluateSession = async (sessionId) => {
  const response = await axiosInstance.post(
    `/api/sessions/${sessionId}/evaluate`
  );

  return response.data;
};
