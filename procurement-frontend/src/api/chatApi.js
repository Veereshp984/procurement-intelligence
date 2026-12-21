
import axiosInstance from "./axiosInstance";

export const sendChatMessage = async (sessionId, message) => {
  const response = await axiosInstance.post(
    `/api/sessions/${sessionId}/chat`,
    {
      message: message,
    }
  );

  return response.data;
};
