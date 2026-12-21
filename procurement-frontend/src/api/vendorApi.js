import axiosInstance from "./axiosInstance";

export const getSessionVendors = async (sessionId) => {
    const response = await axiosInstance.get(
        `api/sessions/${sessionId}/vendors`
    );
    return response.data;
}