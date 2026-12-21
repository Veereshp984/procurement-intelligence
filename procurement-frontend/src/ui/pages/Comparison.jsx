
import { FileSpreadsheet, Download } from "lucide-react";

import VendorTable from "../components/VendorTable";
import VendorComparisonCharts from "../components/VendorComparisonCharts";
import RecommendationPanel from "../components/RecommendationPanel";
import RequirementEvaluation from "../components/RequirementEvaluation";

import exportComparisonExcel from "../../utils/exportComparisonExcel";

function Comparison({ comparison, isLoading, error }) {

  const handleExport = () => {
    if (!comparison) {
      alert("No comparison data available to export.");
      return;
    }

    try {
      exportComparisonExcel(comparison);
    } catch (err) {
      console.error("Excel export failed:", err);
      alert("Failed to export Excel report. Please check the console.");
    }
  };

  return (
    <div>

      {/* Page Header and Export Button */}
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">

        <div>
          <h2 className="text-lg font-semibold text-gray-900">
            Vendor Comparison
          </h2>

          <p className="mt-1 text-sm text-gray-500">
            Compare vendor quotations, rankings, prices, and procurement performance.
          </p>
        </div>

        <button
          type="button"
          onClick={handleExport}
          disabled={!comparison || isLoading || !!error}
          className="flex items-center gap-2 rounded-lg bg-green-700 px-4 py-2.5 text-sm font-medium text-white transition-colors hover:bg-green-800 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <FileSpreadsheet size={18} />
          Export Excel
          <Download size={16} />
        </button>

      </div>

      {/* Error Message */}
      {error && (
        <div className="mb-5 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-600">
          {error}
        </div>
      )}

      {/* Procurement Recommendation */}
      <div className="mb-6">
        <RecommendationPanel
          recommendation={comparison?.procurement_recommendation}
        />
      </div>

      {/* Vendor Comparison Table */}
      <div className="mb-6">
        <VendorTable
          comparison={comparison}
          isLoading={isLoading}
          error={error}
        />
      </div>

      {/* Vendor Analytics Charts */}
      {!isLoading && !error && comparison && (
        <div className="mb-6">
          <VendorComparisonCharts comparison={comparison} />
        </div>
      )}

      {/* Requirement-wise Comparison Matrix */}
      {!isLoading && !error && comparison && (
        <RequirementEvaluation comparison={comparison} />
      )}

    </div>
  );
}

export default Comparison;
