
import * as XLSX from "xlsx-js-style";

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


const headerStyle = {
  fill: {
    patternType: "solid",
    fgColor: { rgb: "1E3A5F" },
  },
  font: {
    bold: true,
    color: { rgb: "FFFFFF" },
    sz: 11,
  },
  alignment: {
    horizontal: "center",
    vertical: "center",
    wrapText: true,
  },
  border: {
    bottom: {
      style: "thin",
      color: { rgb: "CBD5E1" },
    },
  },
};

const greenStyle = {
  fill: {
    patternType: "solid",
    fgColor: { rgb: "DCFCE7" },
  },
  font: {
    color: { rgb: "166534" },
    bold: true,
  },
};

const redStyle = {
  fill: {
    patternType: "solid",
    fgColor: { rgb: "FEE2E2" },
  },
  font: {
    color: { rgb: "991B1B" },
    bold: true,
  },
};
const normalStyle = {
  alignment: {
    vertical: "center",
    horizontal: "left",
    wrapText: true,
  },
  font: {
    name: "Calibri",
    sz: 11,
    color: { rgb: "334155" },
  },
};


function applyHeaderStyle(sheet, columnCount) {
  for (let col = 0; col < columnCount; col++) {
    const address = XLSX.utils.encode_cell({
      r: 0,
      c: col,
    });

    if (sheet[address]) {
      sheet[address].s = headerStyle;
    }
  }

  const range = XLSX.utils.decode_range(sheet["!ref"]);

  sheet["!autofilter"] = {
    ref: XLSX.utils.encode_range(range),
  };

  sheet["!rows"] = [
    { hpt: 30 },
    ...Array.from(
      { length: Math.max(0, range.e.r) },
      () => ({ hpt: 24 })
    ),
  ];
}

function applyBodyStyle(sheet, rowCount, columnCount) {
  for (let row = 1; row <= rowCount; row++) {
    for (let col = 0; col < columnCount; col++) {
      const address = XLSX.utils.encode_cell({
        r: row,
        c: col,
      });

      if (sheet[address] && !sheet[address].s) {
        sheet[address].s = normalStyle;
      }
    }
  }
}

function exportComparisonExcel(comparison) {
  if (!comparison) {
    throw new Error("No comparison data available to export.");
  }

  const vendors = comparison.vendors || [];
  const requirements = comparison.requirements || [];

  const recommendation =
    comparison.procurement_recommendation || {};

  const recommendedVendor = recommendation.recommended_vendor;

  const workbook = XLSX.utils.book_new();

  // =====================================
  // SHEET 1: VENDOR SUMMARY
  // =====================================

  const vendorSummary = vendors.map((vendor) => ({
    "Vendor Name": vendor.vendor_name,
    Rank: vendor.rank ?? "—",
    "Unit Price (INR)": getUnitPrice(vendor) ?? "—",
    "Weighted Score (%)":
      vendor.overall_score != null
        ? Number(vendor.overall_score)
        : "—",
    Eligibility: vendor.eligibility_status ?? "Unknown",
    Recommendation:
      recommendedVendor?.vendor_id === vendor.vendor_id
        ? "Recommended"
        : "Not Recommended",
    "Ranking Reason": vendor.ranking_reason ?? "—",
  }));

  const vendorSheet = XLSX.utils.json_to_sheet(vendorSummary);

  vendorSheet["!cols"] = [
    { wch: 30 },
    { wch: 10 },
    { wch: 20 },
    { wch: 22 },
    { wch: 18 },
    { wch: 22 },
    { wch: 55 },
  ];

  applyHeaderStyle(vendorSheet, 7);
  applyBodyStyle(vendorSheet, vendors.length, 7);

  vendors.forEach((vendor, index) => {
    const row = index + 1;

    const eligibilityCell = `E${row + 1}`;
    const recommendationCell = `F${row + 1}`;
    const priceCell = `C${row + 1}`;
    const scoreCell = `D${row + 1}`;

    const isEligible =
      vendor.eligibility_status === "Eligible";

    if (vendorSheet[eligibilityCell]) {
      vendorSheet[eligibilityCell].s = isEligible
        ? greenStyle
        : redStyle;
    }

    if (vendorSheet[recommendationCell]) {
      vendorSheet[recommendationCell].s =
        recommendedVendor?.vendor_id === vendor.vendor_id
          ? greenStyle
          : normalStyle;
    }

    if (
      vendorSheet[priceCell] &&
      typeof vendorSheet[priceCell].v === "number"
    ) {
      vendorSheet[priceCell].z = '"₹"#,##0.00';
    }

    if (
      vendorSheet[scoreCell] &&
      typeof vendorSheet[scoreCell].v === "number"
    ) {
      vendorSheet[scoreCell].z = '0.00"%"';
    }
  });

  XLSX.utils.book_append_sheet(
    workbook,
    vendorSheet,
    "Vendor Summary"
  );

  // =====================================
  // SHEET 2: REQUIREMENT EVALUATION
  // =====================================

  const requirementRows = [];

  requirements.forEach((requirement) => {
    vendors.forEach((vendor) => {
      const result = vendor.requirement_results?.find(
        (item) => item.requirement_id === requirement.id
      );

      requirementRows.push({
        Requirement: requirement.name,
        Category: requirement.category ?? "—",
        "Expected Value": requirement.expected_value ?? "—",
        Operator: requirement.operator ?? "—",
        Weight: requirement.weight ?? "—",
        Mandatory: requirement.is_mandatory ? "Yes" : "No",
        Vendor: vendor.vendor_name,
        "Actual Value": result?.actual_value ?? "—",
        Result: result?.result ?? "Not Evaluated",
      });
    });
  });

  const requirementSheet =
    XLSX.utils.json_to_sheet(requirementRows);

  requirementSheet["!cols"] = [
    { wch: 24 },
    { wch: 18 },
    { wch: 25 },
    { wch: 15 },
    { wch: 12 },
    { wch: 12 },
    { wch: 30 },
    { wch: 25 },
    { wch: 20 },
  ];

  applyHeaderStyle(requirementSheet, 9);
  applyBodyStyle(requirementSheet, requirementRows.length, 9);

  requirementRows.forEach((row, index) => {
    const cellAddress = `I${index + 2}`;

    const status = String(row.Result).toLowerCase();

    if (requirementSheet[cellAddress]) {
      requirementSheet[cellAddress].s =
        status === "pass"
          ? greenStyle
          : status === "fail"
            ? redStyle
            : normalStyle;
    }
  });

  XLSX.utils.book_append_sheet(
    workbook,
    requirementSheet,
    "Requirement Evaluation"
  );

  // =====================================
  // SHEET 3: PROCUREMENT RECOMMENDATION
  // =====================================

  const recommendationRows = [
    {
      "Session ID": comparison.session_id ?? "—",
      "Recommendation Status": recommendation.status ?? "—",
      "Recommendation Message": recommendation.message ?? "—",
      "Recommended Vendor":
        recommendedVendor?.vendor_name ?? "—",
    },
  ];

  const recommendationSheet =
    XLSX.utils.json_to_sheet(recommendationRows);

  recommendationSheet["!cols"] = [
    { wch: 15 },
    { wch: 25 },
    { wch: 60 },
    { wch: 35 },
  ];

  applyHeaderStyle(recommendationSheet, 4);
  applyBodyStyle(recommendationSheet, 1, 4);

  XLSX.utils.book_append_sheet(
    workbook,
    recommendationSheet,
    "Procurement Recommendation"
  );

  // =====================================
  // DOWNLOAD EXCEL WORKBOOK
  // =====================================

  const fileName =
  `Procurement_Comparison_Styled_Session_${comparison.session_id ?? "Report"}.xlsx`;
  XLSX.writeFile(workbook, fileName, {
    cellStyles: true,
  });
}

export default exportComparisonExcel;
