
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";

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

function VendorComparisonCharts({ comparison }) {
  const vendors = comparison?.vendors || [];

  const scoreData = vendors.map((vendor) => ({
    name: vendor.vendor_name,
    score: Number(vendor.overall_score || 0),
  }));

  const priceData = vendors
    .map((vendor) => ({
      name: vendor.vendor_name,
      price: getUnitPrice(vendor),
    }))
    .filter((vendor) => vendor.price !== null);

  const eligibleCount = vendors.filter(
    (vendor) => vendor.eligibility_status === "Eligible"
  ).length;

  const disqualifiedCount = vendors.filter(
    (vendor) => vendor.eligibility_status === "Disqualified"
  ).length;

  const eligibilityData = [
    { name: "Eligible", value: eligibleCount },
    { name: "Disqualified", value: disqualifiedCount },
  ];

  const COLORS = ["#16A34A", "#DC2626"];

  if (vendors.length === 0) {
    return (
      <div className="rounded-xl border border-gray-200 bg-white p-6">
        <p className="text-sm text-gray-500">
          No vendor data available. Run evaluation first.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">

      {/* Vendor Score Chart */}
      <div className="rounded-xl border border-gray-200 bg-white p-5">
        <h3 className="text-lg font-semibold text-gray-900">
          Vendor Score Comparison
        </h3>

        <p className="mb-5 mt-1 text-sm text-gray-500">
          Weighted evaluation scores across vendors.
        </p>

        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={scoreData}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />

            <XAxis
              dataKey="name"
              tick={{ fontSize: 12 }}
            />

            <YAxis
              domain={[0, 100]}
              tickFormatter={(value) => `${value}%`}
            />

            <Tooltip
              formatter={(value) => [`${Number(value).toFixed(2)}%`, "Score"]}
            />

            <Bar
              dataKey="score"
              fill="#2563EB"
              radius={[6, 6, 0, 0]}
              maxBarSize={65}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Vendor Price Chart */}
      <div className="rounded-xl border border-gray-200 bg-white p-5">
        <h3 className="text-lg font-semibold text-gray-900">
          Vendor Price Comparison
        </h3>

        <p className="mb-5 mt-1 text-sm text-gray-500">
          Compare quoted unit prices in INR.
        </p>

        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={priceData}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />

            <XAxis
              dataKey="name"
              tick={{ fontSize: 12 }}
            />

            <YAxis
              tickFormatter={(value) =>
                `₹${Number(value).toLocaleString("en-IN")}`
              }
            />

            <Tooltip
              formatter={(value) => [
                `₹${Number(value).toLocaleString("en-IN")}`,
                "Unit Price",
              ]}
            />

            <Bar
              dataKey="price"
              fill="#0D9488"
              radius={[6, 6, 0, 0]}
              maxBarSize={65}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Eligibility Chart */}
      <div className="rounded-xl border border-gray-200 bg-white p-5">
        <h3 className="text-lg font-semibold text-gray-900">
          Vendor Eligibility Distribution
        </h3>

        <p className="mb-5 mt-1 text-sm text-gray-500">
          Distribution of eligible and disqualified vendors.
        </p>

        <ResponsiveContainer width="100%" height={300}>
          <PieChart>
            <Pie
              data={eligibilityData}
              dataKey="value"
              nameKey="name"
              cx="50%"
              cy="50%"
              outerRadius={100}
              label={({ name, value }) => `${name}: ${value}`}
            >
              {eligibilityData.map((entry, index) => (
                <Cell
                  key={entry.name}
                  fill={COLORS[index]}
                />
              ))}
            </Pie>

            <Tooltip />
            <Legend />
          </PieChart>
        </ResponsiveContainer>
      </div>

    </div>
  );
}

export default VendorComparisonCharts;
