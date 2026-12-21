
import BuyerRequirementsSection from "../components/BuyerRequirementsSection";

function Requirements({ sessionId }) {
  return (
    <div>
      <div className="mb-6">
        <h2 className="text-lg font-semibold text-gray-900">
          Buyer Requirements
        </h2>

        <p className="mt-1 text-sm text-gray-500">
          Upload your RFQ, extract requirements, review and save them.
        </p>
      </div>

      <BuyerRequirementsSection sessionId={sessionId} />
    </div>
  );
}

export default Requirements;
