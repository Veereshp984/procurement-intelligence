
import AIChatPanel from "../components/AIChatPanel";

function AIAssistant({ sessionId }) {
  return (
    <div>
      <div className="mb-6">
        <h2 className="text-lg font-semibold text-gray-900">
          AI Procurement Assistant
        </h2>

        <p className="mt-1 text-sm text-gray-500">
          Ask questions about RFQ requirements, vendor quotations,
          compliance, and procurement recommendations.
        </p>
      </div>

      <AIChatPanel sessionId={sessionId} />
    </div>
  );
}

export default AIAssistant;
