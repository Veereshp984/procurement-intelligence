
import axiosInstance from "./axiosInstance";

export const createSession = async (sessionData) => {
  const response = await axiosInstance.post(
    "/api/sessions",
    sessionData
  );

  return response.data;
};

export const getSessions = async () => {
  const response = await axiosInstance.get("/api/sessions");

  return response.data;
};

export const getSessionById = async (sessionId) => {
  const response = await axiosInstance.get(
    `/api/sessions/${sessionId}`
  );

  return response.data;
};

export const updateSession = async (sessionId, sessionData) => {
  const response = await axiosInstance.patch(
    `/api/sessions/${sessionId}`,
    sessionData
  );

  return response.data;
};

export const deleteSession = async (sessionId) => {
  await axiosInstance.delete(`/api/sessions/${sessionId}`);
};
