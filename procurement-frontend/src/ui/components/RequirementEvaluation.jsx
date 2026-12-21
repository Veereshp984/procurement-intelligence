
import { CheckCircle2, XCircle, AlertCircle } from "lucide-react";

function getStatusIcon(status) {
  const normalizedStatus = status?.toLowerCase();

  if (normalizedStatus === "pass") {
    return (
      <CheckCircle2
        size={16}
        className="text-green-600 shrink-0"
      />
    );
  }

  if (normalizedStatus === "fail") {
    return (
      <XCircle
        size={16}
        className="text-red-600 shrink-0"
      />
    );
  }

  return (
    <AlertCircle
      size={16}
      className="text-amber-600 shrink-0"
    />
  );
}

function getStatusLabel(status) {
  const normalizedStatus = status?.toLowerCase();

  if (normalizedStatus === "pass") return "Passed";
  if (normalizedStatus === "fail") return "Failed";

  return status || "Not evaluated";
}

function RequirementEvaluation({ comparison }) {
  if (!comparison) return null;

  const requirements = comparison.requirements || [];
  const vendors = comparison.vendors || [];

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-5 mt-6">

      {/* Header */}
      <div>
        <h2 className="text-lg font-semibold text-gray-900">
          Requirement Evaluation
        </h2>

        <p className="text-sm text-gray-500 mt-1">
          Vendor performance against individual RFQ requirements.
        </p>
      </div>

      {/* Evaluation Table */}
      <div className="overflow-x-auto mt-5">
        <table className="w-full text-sm text-left">

          {/* Table Header */}
          <thead>
            <tr className="border-b border-gray-200 text-gray-500">

              <th className="py-3 pr-4 font-medium min-w-36">
                Requirement
              </th>

              <th className="py-3 px-4 font-medium min-w-32">
                Expected Value
              </th>

              {vendors.map((vendor) => (
                <th
                  key={vendor.vendor_id}
                  className="py-3 px-4 font-medium min-w-40"
                >
                  {vendor.vendor_name}
                </th>
              ))}

            </tr>
          </thead>

          {/* Table Body */}
          <tbody>
            {requirements.map((requirement) => (

              <tr
                key={requirement.id}
                className="border-b border-gray-100 hover:bg-gray-50 transition-colors"
              >

                {/* Requirement Name */}
                <td className="py-4 pr-4">
                  <p className="font-medium text-gray-800">
                    {requirement.name}
                  </p>

                  <p className="text-xs text-gray-500 mt-1">
                    Weight: {requirement.weight}
                  </p>
                </td>

                {/* Expected Value */}
                <td className="py-4 px-4 text-gray-600">
                  {requirement.expected_value ?? "—"}
                </td>

                {/* Vendor Results */}
                {vendors.map((vendor) => {

                  const result = vendor.requirement_results?.find(
                    (item) =>
                      item.requirement_id === requirement.id
                  );

                  const status = result?.result;

                  return (
                    <td
                      key={vendor.vendor_id}
                      className="py-4 px-4"
                    >

                      <div className="flex items-center gap-2">
                        {getStatusIcon(status)}

                        <span className="text-gray-700">
                          {getStatusLabel(status)}
                        </span>
                      </div>

                      <p className="text-xs text-gray-500 mt-1">
                        Actual: {result?.actual_value ?? "—"}
                      </p>

                    </td>
                  );
                })}

              </tr>

            ))}
          </tbody>

        </table>
      </div>

      {/* Status Legend */}
      <div className="flex flex-wrap items-center gap-5 mt-5 pt-4 border-t border-gray-100">

        <div className="flex items-center gap-2">
          <CheckCircle2 size={15} className="text-green-600" />
          <span className="text-xs text-gray-500">Passed</span>
        </div>

        <div className="flex items-center gap-2">
          <XCircle size={15} className="text-red-600" />
          <span className="text-xs text-gray-500">Failed</span>
        </div>

        <div className="flex items-center gap-2">
          <AlertCircle size={15} className="text-amber-600" />
          <span className="text-xs text-gray-500">
            Not evaluated / Unknown
          </span>
        </div>

      </div>

    </div>
  );
}

export default RequirementEvaluation;
