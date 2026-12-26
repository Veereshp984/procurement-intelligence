
import {
  Users,
  CheckCircle2,
  XCircle,
  IndianRupee,
  TrendingUp,
  Trophy,
  FileCheck,
  AlertTriangle,
  ArrowUpRight,
  Activity,
} from "lucide-react";

import SummaryCard from "../components/SummaryCard";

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

function Overview({ comparison, isLoading, sessionId, setSessionId }) {
  const vendors = comparison?.vendors || [];

  const eligibleVendors = vendors.filter(
    (vendor) => vendor.eligibility_status === "Eligible"
  );

  const disqualifiedVendors = vendors.filter(
    (vendor) => vendor.eligibility_status === "Disqualified"
  );

  const eligiblePrices = eligibleVendors
    .map((vendor) => ({
      vendor,
      price: getUnitPrice(vendor),
    }))
    .filter((item) => item.price !== null);

  const lowestPriceItem =
    eligiblePrices.length > 0
      ? eligiblePrices.reduce((lowest, current) =>
          current.price < lowest.price ? current : lowest
        )
      : null;

  const lowestPrice = lowestPriceItem?.price ?? null;
  const lowestPriceVendor = lowestPriceItem?.vendor ?? null;

  const recommendation =
    comparison?.procurement_recommendation;

  const recommendedVendor = recommendation?.recommended_vendor;

  const sortedVendors = [...vendors].sort(
    (a, b) =>
      Number(b.overall_score || 0) -
      Number(a.overall_score || 0)
  );

  const averageScore =
    vendors.length > 0
      ? vendors.reduce(
          (total, vendor) =>
            total + Number(vendor.overall_score || 0),
          0
        ) / vendors.length
      : 0;

  const eligibilityPercentage =
    vendors.length > 0
      ? (eligibleVendors.length / vendors.length) * 100
      : 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <Activity size={20} className="text-blue-600" />
            <h2 className="text-xl font-bold text-gray-900">
              Procurement Overview
            </h2>
          </div>

          <p className="mt-1 text-sm text-gray-500">
            Monitor procurement performance, vendor eligibility and evaluation results.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <SummaryCard
          title="Total Vendors"
          value={isLoading ? "..." : vendors.length}
          description="Vendors evaluated"
          icon={Users}
        />

        <SummaryCard
          title="Eligible Vendors"
          value={isLoading ? "..." : eligibleVendors.length}
          description="Meeting all mandatory requirements"
          icon={CheckCircle2}
        />

        <SummaryCard
          title="Disqualified Vendors"
          value={isLoading ? "..." : disqualifiedVendors.length}
          description="Failed mandatory requirements"
          icon={XCircle}
        />

        <SummaryCard
          title="Lowest Eligible Unit Price"
          value={isLoading ? "..." : formatPrice(lowestPrice)}
          description={
            lowestPriceVendor
              ? `Offered by ${lowestPriceVendor.vendor_name}`
              : "No eligible vendor price available"
          }
          icon={IndianRupee}
        />
      </div>

      {isLoading ? (
        <div className="rounded-2xl border border-gray-200 bg-white p-8 text-center text-sm text-gray-500">
          Loading procurement dashboard...
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-5 xl:grid-cols-3">
            <div className="rounded-2xl border border-gray-200 bg-white p-6 xl:col-span-2">
              <div className="mb-5 flex items-center justify-between">
                <div>
                  <h3 className="font-semibold text-gray-900">
                    Procurement Recommendation
                  </h3>
                  <p className="mt-1 text-sm text-gray-500">
                    AI-powered vendor evaluation outcome
                  </p>
                </div>

                <div className="rounded-xl bg-green-50 p-3">
                  <Trophy size={22} className="text-green-600" />
                </div>
              </div>

              {recommendedVendor ? (
                <div className="rounded-xl border border-green-200 bg-green-50 p-5">
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <span className="rounded-full bg-green-100 px-3 py-1 text-xs font-semibold text-green-700">
                      Recommended Vendor
                    </span>

                    <CheckCircle2 size={20} className="text-green-600" />
                  </div>

                  <h3 className="text-xl font-bold text-gray-900">
                    {recommendedVendor.vendor_name}
                  </h3>

                  <p className="mt-2 text-sm text-gray-600">
                    {recommendation?.message ||
                      "This vendor is recommended based on the procurement evaluation."}
                  </p>

                  <div className="mt-5 flex flex-wrap gap-6">
                    <div>
                      <p className="text-xs text-gray-500">
                        Overall Score
                      </p>
                      <p className="mt-1 text-xl font-bold text-green-700">
                        {Number(
                          recommendedVendor.overall_score ?? 100
                        ).toFixed(2)}%
                      </p>
                    </div>

                    <div>
                      <p className="text-xs text-gray-500">
                        Unit Price
                      </p>
                      <p className="mt-1 text-xl font-bold text-gray-900">
                        {formatPrice(
                          getUnitPrice(
                            vendors.find(
                              (vendor) =>
                                vendor.vendor_id ===
                                recommendedVendor.vendor_id
                            ) || {}
                          )
                        )}
                      </p>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="rounded-xl bg-gray-50 p-6 text-center">
                  <AlertTriangle
                    size={28}
                    className="mx-auto text-amber-500"
                  />
                  <p className="mt-3 font-medium text-gray-800">
                    {recommendation?.conditional_vendor
                      ? `Conditional: ${recommendation.conditional_vendor.vendor_name}`
                      : "No vendor recommendation available"}
                  </p>
                  <p className="mt-1 text-sm text-gray-500">
                    {recommendation?.message ||
                      "Complete vendor evaluation to view the recommendation."}
                  </p>
                </div>
              )}
            </div>

            <div className="rounded-2xl border border-gray-200 bg-white p-6">
              <div className="mb-5 flex items-center gap-2">
                <FileCheck size={20} className="text-blue-600" />
                <h3 className="font-semibold text-gray-900">
                  Procurement Status
                </h3>
              </div>

              <div className="space-y-5">
                <div>
                  <div className="mb-2 flex justify-between text-sm">
                    <span className="text-gray-500">
                      Eligible Vendors
                    </span>
                    <span className="font-semibold text-gray-900">
                      {eligibleVendors.length}/{vendors.length}
                    </span>
                  </div>

                  <div className="h-2.5 overflow-hidden rounded-full bg-gray-100">
                    <div
                      className="h-full rounded-full bg-green-500 transition-all"
                      style={{ width: `${eligibilityPercentage}%` }}
                    />
                  </div>
                </div>

                <div className="border-t border-gray-100 pt-4">
                  <p className="text-sm text-gray-500">
                    Average Vendor Score
                  </p>
                  <p className="mt-1 text-2xl font-bold text-gray-900">
                    {averageScore.toFixed(2)}%
                  </p>
                </div>

                <div className="border-t border-gray-100 pt-4">
                  <p className="text-sm text-gray-500">
                    Evaluation Status
                  </p>
                  <div className="mt-2 flex items-center gap-2">
                    <span className={`h-2.5 w-2.5 rounded-full ${
                      comparison ? "bg-green-500" : "bg-amber-500"
                    }`} />
                    <span className="text-sm font-medium text-gray-800">
                      {comparison ? "Evaluation Available" : "Pending Evaluation"}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-5 xl:grid-cols-3">
            <div className="rounded-2xl border border-gray-200 bg-white p-6 xl:col-span-2">
              <div className="mb-6 flex items-center justify-between">
                <div>
                  <h3 className="font-semibold text-gray-900">
                    Vendor Performance
                  </h3>
                  <p className="mt-1 text-sm text-gray-500">
                    Weighted evaluation scores by vendor
                  </p>
                </div>

                <TrendingUp size={21} className="text-blue-600" />
              </div>

              {sortedVendors.length > 0 ? (
                <div className="space-y-5">
                  {sortedVendors.map((vendor) => {
                    const score = Number(
                      vendor.overall_score || 0
                    );

                    const isEligible =
                      vendor.eligibility_status === "Eligible";

                    return (
                      <div key={vendor.vendor_id}>
                        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                          <div>
                            <p className="text-sm font-semibold text-gray-800">
                              {vendor.vendor_name}
                            </p>
                            <p className="mt-0.5 text-xs text-gray-500">
                              {vendor.eligibility_status}
                            </p>
                          </div>

                          <span className="text-sm font-bold text-gray-900">
                            {score.toFixed(2)}%
                          </span>
                        </div>

                        <div className="h-3 overflow-hidden rounded-full bg-gray-100">
                          <div
                            className={`h-full rounded-full transition-all ${
                              isEligible
                                ? "bg-green-500"
                                : "bg-blue-500"
                            }`}
                            style={{
                              width: `${Math.min(100, Math.max(0, score))}%`,
                            }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <p className="py-8 text-center text-sm text-gray-500">
                  No vendor performance data available.
                </p>
              )}
            </div>

            <div className="rounded-2xl border border-gray-200 bg-white p-6">
              <h3 className="font-semibold text-gray-900">
                Vendor Eligibility
              </h3>

              <p className="mt-1 text-sm text-gray-500">
                Distribution of evaluated vendors
              </p>

              <div className="my-7 flex justify-center">
                <div
                  className="relative flex h-40 w-40 items-center justify-center rounded-full"
                  style={{
                    background: vendors.length
                      ? `conic-gradient(#16a34a 0% ${eligibilityPercentage}%, #ef4444 ${eligibilityPercentage}% 100%)`
                      : "#e5e7eb",
                  }}
                >
                  <div className="flex h-28 w-28 flex-col items-center justify-center rounded-full bg-white">
                    <span className="text-3xl font-bold text-gray-900">
                      {vendors.length}
                    </span>
                    <span className="text-xs text-gray-500">
                      Total Vendors
                    </span>
                  </div>
                </div>
              </div>

              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="h-3 w-3 rounded-sm bg-green-500" />
                    <span className="text-sm text-gray-600">
                      Eligible
                    </span>
                  </div>
                  <span className="text-sm font-semibold text-gray-900">
                    {eligibleVendors.length}
                  </span>
                </div>

                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="h-3 w-3 rounded-sm bg-red-500" />
                    <span className="text-sm text-gray-600">
                      Disqualified
                    </span>
                  </div>
                  <span className="text-sm font-semibold text-gray-900">
                    {disqualifiedVendors.length}
                  </span>
                </div>
              </div>
            </div>
          </div>

          <div className="rounded-2xl border border-gray-200 bg-white">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-100 p-5">
              <div>
                <h3 className="font-semibold text-gray-900">
                  Vendor Overview
                </h3>
                <p className="mt-1 text-sm text-gray-500">
                  Summary of vendor evaluation results
                </p>
              </div>

              <div className="flex items-center gap-2 text-sm text-gray-500">
                <Users size={17} />
                {vendors.length} Vendors
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-gray-50 text-gray-500">
                  <tr>
                    <th className="px-5 py-3 font-medium">Vendor</th>
                    <th className="px-5 py-3 font-medium">Unit Price</th>
                    <th className="px-5 py-3 font-medium">Score</th>
                    <th className="px-5 py-3 font-medium">Eligibility</th>
                    <th className="px-5 py-3 font-medium">Rank</th>
                  </tr>
                </thead>

                <tbody>
                  {sortedVendors.map((vendor) => (
                    <tr
                      key={vendor.vendor_id}
                      className="border-t border-gray-100 transition-colors hover:bg-gray-50"
                    >
                      <td className="px-5 py-4 font-medium text-gray-900">
                        {vendor.vendor_name}
                      </td>

                      <td className="px-5 py-4 text-gray-600">
                        {formatPrice(getUnitPrice(vendor))}
                      </td>

                      <td className="px-5 py-4 font-medium text-gray-800">
                        {Number(
                          vendor.overall_score || 0
                        ).toFixed(2)}%
                      </td>

                      <td className="px-5 py-4">
                        <span
                          className={`rounded-full px-3 py-1 text-xs font-medium ${
                            vendor.eligibility_status === "Eligible"
                              ? "bg-green-50 text-green-700"
                              : "bg-red-50 text-red-700"
                          }`}
                        >
                          {vendor.eligibility_status}
                        </span>
                      </td>

                      <td className="px-5 py-4 text-gray-600">
                        {vendor.rank ?? "—"}
                      </td>
                    </tr>
                  ))}

                  {vendors.length === 0 && (
                    <tr>
                      <td
                        colSpan="5"
                        className="px-5 py-10 text-center text-gray-500"
                      >
                        No vendor data available for this session.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            <div className="flex items-center justify-between border-t border-gray-100 px-5 py-3">
              <p className="text-xs text-gray-500">
                Showing {vendors.length} vendors
              </p>

              <div className="flex items-center gap-1 text-xs text-gray-500">
                Procurement Analytics
                <ArrowUpRight size={14} />
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

export default Overview;
