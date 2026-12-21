
function RecommendationPanel({ recommendation }) {
  if (!recommendation) {
    return null;
  }

  const recommendedVendor = recommendation.recommended_vendor;

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-5 mt-6">
      <h2 className="text-lg font-semibold text-gray-900">
        Procurement Recommendation
      </h2>

      <p className="text-sm text-gray-500 mt-1">
        AI-powered vendor evaluation outcome
      </p>

      <div className="mt-4 bg-gray-50 rounded-lg p-4">
        <p className="text-sm text-gray-600">
          {recommendation.message}
        </p>

        {recommendedVendor && (
          <div className="mt-4">
            <p className="text-xs text-gray-500">
              Recommended Vendor
            </p>

            <h3 className="text-lg font-semibold text-gray-900 mt-1">
              {recommendedVendor.vendor_name}
            </h3>

            <div className="flex gap-4 mt-2 text-sm text-gray-600">
              <span>
                Score: {recommendedVendor.overall_score}%
              </span>

              <span>
                Rank: #{recommendedVendor.rank}
              </span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default RecommendationPanel;
