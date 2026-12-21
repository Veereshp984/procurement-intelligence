
function getUnitPrice(vendor) {
  const priceField = vendor.extracted_data?.find(
    (field) =>
      ["unit_price", "price per unit"].includes(
        field.field_name?.toLowerCase()
      )
  );

  const value = priceField?.normalized_value ?? priceField?.value;

  if (value == null) return null;

  const number = Number(value);

  return Number.isFinite(number) ? number : null;
}

function formatPrice(value) {
  if (value == null) return "—";

  return `₹${value.toLocaleString("en-IN")}`;
}

function VendorTable({ comparison, isLoading, error }) {
  if (isLoading) {
    return (
      <div className="rounded-xl border border-gray-200 bg-white p-6">
        Loading evaluation results...
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-xl border border-gray-200 bg-white p-6">
        <p className="text-sm text-red-600">{error}</p>
      </div>
    );
  }

  if (!comparison) {
    return (
      <div className="rounded-xl border border-gray-200 bg-white p-6">
        No evaluation data available.
      </div>
    );
  }

  const vendors = comparison.vendors || [];

  const recommendedVendor =
    comparison.procurement_recommendation?.recommended_vendor;

  return (
    <div className="overflow-hidden rounded-xl border border-gray-200 bg-white">

      {/* Header */}
      <div className="border-b border-gray-200 p-5">
        <h2 className="text-lg font-semibold text-gray-900">
          Vendor Comparison
        </h2>

        <p className="mt-1 text-sm text-gray-500">
          Evaluation results for session {comparison.session_id}
        </p>
      </div>

      {/* Comparison Table */}
      <div className="overflow-x-auto">
        <table className="w-full min-w-212.5 text-left">

          <thead className="bg-gray-50 text-sm text-gray-500">
            <tr>
              <th className="px-5 py-4">Rank</th>
              <th className="px-5 py-4">Vendor</th>
              <th className="px-5 py-4">Unit Price</th>
              <th className="px-5 py-4">Weighted Score</th>
              <th className="px-5 py-4">Eligibility</th>
              <th className="px-5 py-4">Recommendation</th>
            </tr>
          </thead>

          <tbody>
            {vendors.map((vendor) => {
              const isRecommended =
                recommendedVendor?.vendor_id === vendor.vendor_id;

              const isEligible =
                vendor.eligibility_status === "Eligible";

              const score = Number(vendor.overall_score || 0);

              return (
                <tr
                  key={vendor.vendor_id}
                  className={`border-t border-gray-100 text-sm transition-colors ${
                    isRecommended ? "bg-green-50/40" : "hover:bg-gray-50"
                  }`}
                >

                  {/* Rank */}
                  <td className="px-5 py-5">
                    <span className="font-semibold text-gray-700">
                      {vendor.rank ? `#${vendor.rank}` : "—"}
                    </span>
                  </td>

                  {/* Vendor */}
                  <td className="px-5 py-5">
                    <div className="font-medium text-gray-900">
                      {vendor.vendor_name}
                    </div>

                    {vendor.ranking_reason && (
                      <p className="mt-1 max-w-xs text-xs text-gray-500">
                        {vendor.ranking_reason}
                      </p>
                    )}
                  </td>

                  {/* Price */}
                  <td className="px-5 py-5 font-medium text-gray-700">
                    {formatPrice(getUnitPrice(vendor))}
                  </td>

                  {/* Score */}
                  <td className="px-5 py-5">
                    <div className="w-36">
                      <div className="mb-2 flex justify-between">
                        <span className="font-semibold text-gray-800">
                          {Number.isFinite(score)
                            ? `${score.toFixed(2)}%`
                            : "—"}
                        </span>
                      </div>

                      <div className="h-2 overflow-hidden rounded-full bg-gray-100">
                        <div
                          className={`h-full rounded-full ${
                            isEligible ? "bg-green-500" : "bg-red-400"
                          }`}
                          style={{
                            width: `${Math.min(100, Math.max(0, score))}%`,
                          }}
                        />
                      </div>
                    </div>
                  </td>

                  {/* Eligibility */}
                  <td className="px-5 py-5">
                    <span
                      className={`inline-flex rounded-full px-3 py-1 text-xs font-medium ${
                        isEligible
                          ? "bg-green-50 text-green-700"
                          : "bg-red-50 text-red-700"
                      }`}
                    >
                      {vendor.eligibility_status || "Unknown"}
                    </span>
                  </td>

                  {/* Recommendation */}
                  <td className="px-5 py-5">
                    {isRecommended ? (
                      <span className="inline-flex rounded-full bg-green-50 px-3 py-1 text-xs font-medium text-green-700">
                        Recommended
                      </span>
                    ) : (
                      <span className="text-gray-400">—</span>
                    )}
                  </td>

                </tr>
              );
            })}

            {vendors.length === 0 && (
              <tr>
                <td
                  colSpan="6"
                  className="px-5 py-10 text-center text-gray-500"
                >
                  No vendors found. Run vendor evaluation first.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Footer */}
      <div className="border-t border-gray-100 px-5 py-3">
        <p className="text-xs text-gray-500">
          Vendor rankings and scores are based on the backend evaluation results.
        </p>
      </div>

    </div>
  );
}

export default VendorTable;
