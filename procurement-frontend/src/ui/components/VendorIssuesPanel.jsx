
function VendorIssuesPanel({ vendorIssues }) {
  if (!vendorIssues || vendorIssues.length === 0) {
    return (
      <div className="bg-white border border-gray-200 rounded-xl p-5 mt-6">
        <h2 className="text-lg font-semibold text-gray-900">
          Vendor Issues
        </h2>

        <p className="text-sm text-gray-500 mt-2">
          No vendor issues found.
        </p>
      </div>
    );
  }

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-5 mt-6">
      <h2 className="text-lg font-semibold text-gray-900">
        Vendor Issues
      </h2>

      <p className="text-sm text-gray-500 mt-1">
        Mandatory requirements that vendors failed or need to verify.
      </p>

      <div className="space-y-4 mt-5">
        {vendorIssues.map((vendor) => (
          <div
            key={vendor.vendor_id}
            className="border border-gray-200 rounded-lg p-4"
          >
            <div className="flex flex-wrap justify-between gap-2">
              <h3 className="font-semibold text-gray-900">
                {vendor.vendor_name}
              </h3>

              <span className="text-xs text-red-700 bg-red-50 px-3 py-1 rounded-full">
                {vendor.eligibility_status}
              </span>
            </div>

            <div className="space-y-3 mt-4">
              {vendor.issues.map((issue, index) => (
                <div
                  key={`${vendor.vendor_id}-${issue.requirement}-${index}`}
                  className="bg-gray-50 rounded-lg p-3"
                >
                  <p className="text-sm font-medium text-gray-800">
                    {issue.requirement}
                  </p>

                  <p className="text-xs text-red-600 mt-1">
                    {issue.status}
                  </p>

                  <p className="text-sm text-gray-600 mt-2">
                    Expected: {issue.expected_value ?? "Not available"}
                  </p>

                  <p className="text-sm text-gray-600">
                    Actual: {issue.actual_value ?? "Not available"}
                  </p>

                  <p className="text-sm text-gray-500 mt-2">
                    {issue.explanation}
                  </p>

                  <p className="text-sm text-gray-700 mt-2">
                    Action: {issue.action}
                  </p>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default VendorIssuesPanel;
