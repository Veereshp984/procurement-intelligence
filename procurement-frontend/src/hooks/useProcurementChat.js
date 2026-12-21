
import { useState } from "react";
import { sendChatMessage } from "../api/chatApi";

const initialMessages = [
  {
    id: 1,
    text: "Hello! I can help you understand vendor evaluations, compare quotations, and explain procurement decisions.",
    sender: "assistant",
    sources: [],
  },
];

function useProcurementChat(sessionId) {
  const [messages, setMessages] = useState(initialMessages);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  async function sendMessage(message) {
    if (!message.trim() || isLoading) return;

    const userMessage = {
      id: Date.now(),
      text: message.trim(),
      sender: "user",
      sources: [],
    };

    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);
    setError(null);

    try {
      const response = await sendChatMessage(
        sessionId,
        message.trim()
      );
      console.log("RAW AI RESPONSE:", response.answer);
      console.log("RESPONSE WITH ESCAPED CHARACTERS:", JSON.stringify(response.answer));
      console.log("AI SOURCES:", response.sources);
      console.log(
  "FIRST EVALUATION SOURCE:",
  JSON.stringify(response.sources[0], null, 2)
);

console.log(
  "FIRST REQUIREMENT SOURCE:",
  JSON.stringify(response.sources[1], null, 2)
);

console.log(
  "FAILED REQUIREMENT SOURCE:",
  JSON.stringify(response.sources[20], null, 2)
);
      const assistantMessage = {
        id: Date.now() + 1,
        text: response.answer,
        sender: "assistant",
        sources: response.sources || [],
      };

      setMessages((prev) => [...prev, assistantMessage]);

    } catch (err) {
      console.error("Chat API error:", err);

      setError(
        err.response?.data?.detail ||
        "Failed to generate an answer. Please try again."
      );

    } finally {
      setIsLoading(false);
    }
  }

  function clearMessages() {
    setMessages(initialMessages);
    setError(null);
  }

  return {
    messages,
    isLoading,
    error,
    sendMessage,
    clearMessages,
  };
}

export default useProcurementChat;
