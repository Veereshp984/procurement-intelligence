
import { useState } from "react";
import { Play, LoaderCircle } from "lucide-react";

import RequirementEvaluation from "../components/RequirementEvaluation";
import VendorIssuesPanel from "../components/VendorIssuesPanel";

function Evaluation({
  comparison,
  sessionId,
  runEvaluation,
  isEvaluating,
  isLoading,
  error,
}) {
  const [successMessage, setSuccessMessage] = useState("");

  const handleEvaluate = async () => {
    setSuccessMessage("");

    try {
      await runEvaluation(sessionId);
      setSuccessMessage("Vendor evaluation completed successfully.");
    } catch (err) {
      console.error("Evaluation failed:", err);
    }
  };

  return (
    <div>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">
            Vendor Evaluation
          </h2>

          <p className="mt-1 text-sm text-gray-500">
            Evaluate vendor quotations against saved buyer requirements.
          </p>
        </div>

        <button
          type="button"
          onClick={handleEvaluate}
          disabled={isEvaluating || !sessionId}
          className="flex items-center gap-2 rounded-lg bg-gray-900 px-5 py-3 text-sm font-medium text-white transition-colors hover:bg-gray-800 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {isEvaluating ? (
            <>
              <LoaderCircle size={18} className="animate-spin" />
              Evaluating...
            </>
          ) : (
            <>
              <Play size={18} />
              Evaluate Vendors
            </>
          )}
        </button>
      </div>

      {successMessage && (
        <div className="mb-5 rounded-lg border border-green-200 bg-green-50 p-4 text-sm text-green-700">
          {successMessage}
        </div>
      )}

      {error && (
        <div className="mb-5 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-600">
          {error}
        </div>
      )}

      {isLoading ? (
        <p className="text-sm text-gray-500">
          Loading evaluation results...
        </p>
      ) : (
        <>
          <VendorIssuesPanel
            vendorIssues={
              comparison?.procurement_recommendation?.vendor_issues
            }
          />

          <RequirementEvaluation comparison={comparison} />
        </>
      )}
    </div>
  );
}

export default Evaluation;
