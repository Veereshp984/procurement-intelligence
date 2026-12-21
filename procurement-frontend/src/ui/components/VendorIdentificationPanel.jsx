import { useState } from "react";
import {
  Building2,
  CheckCircle2,
  AlertCircle,
  Search,
  Loader2,
} from "lucide-react";

function VendorIdentificationPanel({
  document,
  onIdentify,
  onConfirm,
}) {
  const [vendorName, setVendorName] = useState(
    document.detected_vendor_name || ""
  );

  const [isIdentifying, setIsIdentifying] = useState(false);
  const [isConfirming, setIsConfirming] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  const status = document.vendor_identification_status?.toLowerCase();

  const confidence = document.vendor_identification_confidence;

  const handleIdentify = async () => {
    setIsIdentifying(true);
    setError(null);
    setSuccess(null);

    try {
      const result = await onIdentify(document.id);

      setVendorName(result.detected_vendor_name || "");
      setSuccess("Vendor identification completed.");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Vendor identification failed."
      );
    } finally {
      setIsIdentifying(false);
    }
  };

  const handleConfirm = async () => {
    if (!vendorName.trim()) {
      setError("Please enter a valid vendor name.");
      return;
    }

    setIsConfirming(true);
    setError(null);
    setSuccess(null);

    try {
      await onConfirm(document.id, vendorName.trim());
      setSuccess("Vendor confirmed successfully.");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Vendor confirmation failed."
      );
    } finally {
      setIsConfirming(false);
    }
  };

  return (
    <div className="mt-4 rounded-xl border border-gray-200 bg-white p-4">

      <div className="flex items-center gap-2">
        <Building2 size={19} className="text-gray-500" />

        <h3 className="font-semibold text-gray-900">
          Vendor Identification
        </h3>
      </div>

      {document.processing_status?.toLowerCase() !== "completed" ? (
        <p className="mt-3 text-sm text-gray-500">
          Process this document before identifying its vendor.
        </p>
      ) : (
        <>
          <div className="mt-4">
            <p className="text-xs text-gray-500">
              Detected Vendor
            </p>

            <input
              type="text"
              value={vendorName}
              onChange={(event) => setVendorName(event.target.value)}
              placeholder="Vendor name"
              disabled={status === "confirmed"}
              className="mt-2 w-full rounded-lg border border-gray-200 px-3 py-2 text-sm outline-none focus:border-gray-500 disabled:bg-gray-50"
            />
          </div>

          {confidence != null && (
            <div className="mt-3">
              <p className="text-xs text-gray-500">
                AI Confidence
              </p>

              <p className="mt-1 text-sm font-medium text-gray-800">
                {(confidence * 100).toFixed(1)}%
              </p>
            </div>
          )}

          {document.vendor_identification_evidence && (
            <div className="mt-3 rounded-lg bg-gray-50 p-3">
              <p className="text-xs font-medium text-gray-500">
                Identification Evidence
              </p>

              <p className="mt-1 text-sm text-gray-600">
                {document.vendor_identification_evidence}
              </p>
            </div>
          )}

          {status === "confirmed" && (
            <div className="mt-3 flex items-center gap-2 text-sm text-green-700">
              <CheckCircle2 size={16} />
              Vendor confirmed
            </div>
          )}

          <div className="mt-4 flex flex-wrap gap-3">

            {status !== "confirmed" && (
              <>
                <button
                  type="button"
                  onClick={handleIdentify}
                  disabled={isIdentifying || isConfirming}
                  className="flex items-center gap-2 rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
                >
                  {isIdentifying ? (
                    <Loader2 size={15} className="animate-spin" />
                  ) : (
                    <Search size={15} />
                  )}

                  {isIdentifying ? "Identifying..." : "Identify Vendor"}
                </button>

                <button
                  type="button"
                  onClick={handleConfirm}
                  disabled={isConfirming || isIdentifying}
                  className="flex items-center gap-2 rounded-lg bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-800 disabled:opacity-50"
                >
                  {isConfirming ? "Confirming..." : "Confirm Vendor"}
                </button>
              </>
            )}

          </div>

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
        </>
      )}

    </div>
  );
}

export default VendorIdentificationPanel;
