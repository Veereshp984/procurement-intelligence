
import { useState, useEffect } from "react";
import {
  Sparkles,
  CheckCircle2,
  FileText,
  Loader2,
} from "lucide-react";

function VendorDataPanel({
  document,
  onExtract,
  onNormalize,
  onFetch,
}) {
  const [extractedData, setExtractedData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isExtracting, setIsExtracting] = useState(false);
  const [isNormalizing, setIsNormalizing] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  const isConfirmed =
    document.vendor_identification_status?.toLowerCase() === "confirmed";

  useEffect(() => {
    let isActive = true;

    const fetchSavedData = async () => {
      setIsLoading(true);
      setError(null);

      try {
        const data = await onFetch(document.id);

        if (isActive && data.extracted_fields?.length > 0) {
          setExtractedData(data);
        }
      } catch (err) {
        if (isActive && err.response?.status !== 404) {
          setError(
            err.response?.data?.detail ||
              err.message ||
              "Failed to load saved vendor data."
          );
        }
      } finally {
        if (isActive) {
          setIsLoading(false);
        }
      }
    };

    if (isConfirmed) {
      fetchSavedData();
    } else {
      setIsLoading(false);
    }

    return () => {
      isActive = false;
    };
  }, [document.id, isConfirmed, onFetch]);

  const handleExtract = async () => {
    setIsExtracting(true);
    setError(null);
    setSuccess(null);

    try {
      const data = await onExtract(document.id);
      setExtractedData(data);
      setSuccess("Vendor data extracted and saved successfully.");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Vendor data extraction failed."
      );
    } finally {
      setIsExtracting(false);
    }
  };

  const handleNormalize = async () => {
    setIsNormalizing(true);
    setError(null);
    setSuccess(null);

    try {
      await onNormalize(document.id);

      const updatedData = await onFetch(document.id);
      setExtractedData(updatedData);

      setSuccess("Vendor data normalized successfully.");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Normalization failed."
      );
    } finally {
      setIsNormalizing(false);
    }
  };

  if (!isConfirmed) {
    return null;
  }

  return (
    <div className="mt-4 rounded-xl border border-gray-200 bg-white p-4">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h3 className="font-semibold text-gray-900">
            Vendor Data Extraction
          </h3>

          <p className="mt-1 text-xs text-gray-500">
            Extract structured information from the quotation.
          </p>
        </div>

        <Sparkles size={20} className="text-gray-500" />
      </div>

      <div className="mt-4 flex flex-wrap gap-3">
        <button
          type="button"
          onClick={handleExtract}
          disabled={isExtracting || isNormalizing || isLoading}
          className="flex items-center gap-2 rounded-lg bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-800 disabled:opacity-50"
        >
          {isExtracting ? (
            <Loader2 size={15} className="animate-spin" />
          ) : (
            <Sparkles size={15} />
          )}

          {isExtracting ? "Extracting..." : "Extract Vendor Data"}
        </button>

        <button
          type="button"
          onClick={handleNormalize}
          disabled={
            !extractedData ||
            isLoading ||
            isExtracting ||
            isNormalizing
          }
          className="rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
        >
          {isNormalizing ? "Normalizing..." : "Normalize Data"}
        </button>
      </div>

      {isLoading && (
        <div className="mt-4 flex items-center gap-2 text-sm text-gray-500">
          <Loader2 size={16} className="animate-spin" />
          Loading saved vendor data...
        </div>
      )}

      {error && (
        <p className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-600">
          {error}
        </p>
      )}

      {success && (
        <p className="mt-3 rounded-lg bg-green-50 p-3 text-sm text-green-700">
          {success}
        </p>
      )}

      {extractedData && (
        <div className="mt-5">
          <div className="mb-4">
            <h4 className="font-medium text-gray-900">
              {extractedData.vendor_name || "Extracted Vendor Information"}
            </h4>

            <p className="mt-1 text-xs text-gray-500">
              {extractedData.document_type}
            </p>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-gray-200 text-gray-500">
                  <th className="py-3 pr-4">Field</th>
                  <th className="px-4 py-3">Extracted Value</th>
                  <th className="px-4 py-3">Normalized Value</th>
                  <th className="px-4 py-3">Confidence</th>
                </tr>
              </thead>

              <tbody>
                {extractedData.extracted_fields?.map((field, index) => (
                  <tr
                    key={`${field.field_name}-${index}`}
                    className="border-b border-gray-100"
                  >
                    <td className="py-3 pr-4 font-medium text-gray-800">
                      {field.field_name}
                    </td>

                    <td className="px-4 py-3 text-gray-600">
                      {field.extracted_value ?? "—"}
                    </td>

                    <td className="px-4 py-3 text-gray-600">
                      {field.normalized_value ?? "Not normalized"}
                      {field.normalized_unit || field.unit
                        ? ` ${field.normalized_unit || field.unit}`
                        : ""}
                    </td>

                    <td className="px-4 py-3">
                      {((field.confidence_score ?? 0) * 100).toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-4 space-y-3">
            {extractedData.extracted_fields?.map((field, index) => (
              field.evidence_text && (
                <div
                  key={`${field.field_name}-evidence-${index}`}
                  className="rounded-lg bg-gray-50 p-3"
                >
                  <div className="flex items-center gap-2">
                    <FileText size={15} className="text-gray-500" />

                    <p className="text-sm font-medium text-gray-800">
                      {field.field_name}
                    </p>

                    {field.page_number && (
                      <span className="text-xs text-gray-500">
                        Page {field.page_number}
                      </span>
                    )}
                  </div>

                  <p className="mt-2 text-sm text-gray-600">
                    {field.evidence_text}
                  </p>
                </div>
              )
            ))}
          </div>

          <div className="mt-4 flex items-center gap-2 text-xs text-green-700">
            <CheckCircle2 size={15} />
            Extraction results saved by backend.
          </div>
        </div>
      )}
    </div>
  );
}

export default VendorDataPanel;
