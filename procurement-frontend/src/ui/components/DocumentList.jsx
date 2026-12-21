
import { useState } from "react";
import {
  FileText,
  Play,
  CheckCircle2,
  Clock,
  AlertCircle,
  Loader2,
} from "lucide-react";

import VendorIdentificationPanel from "./VendorIdentificationPanel";
import VendorDataPanel from "./VendorDataPanel";

function DocumentList({
  documents,
  onProcess,
  onIdentify,
  onConfirm,
  onExtract,
  onNormalize,
  onFetch,
}) {
  const [processingId, setProcessingId] = useState(null);
  const [error, setError] = useState(null);

  const handleProcess = async (documentId) => {
    setProcessingId(documentId);
    setError(null);

    try {
      await onProcess(documentId);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Document processing failed."
      );
    } finally {
      setProcessingId(null);
    }
  };

  function getStatusIcon(status) {
    switch (status?.toLowerCase()) {
      case "completed":
        return <CheckCircle2 size={16} className="text-green-600" />;

      case "processing":
        return <Loader2 size={16} className="text-blue-600 animate-spin" />;

      case "failed":
        return <AlertCircle size={16} className="text-red-600" />;

      default:
        return <Clock size={16} className="text-gray-500" />;
    }
  }

  if (!documents || documents.length === 0) {
    return (
      <div className="rounded-xl border border-gray-200 bg-white p-6 mt-6">
        <h2 className="font-semibold text-gray-900">
          Uploaded Documents
        </h2>

        <p className="text-sm text-gray-500 mt-3">
          No documents uploaded yet.
        </p>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-gray-200 bg-white p-5 mt-6">
      <h2 className="font-semibold text-gray-900">
        Uploaded Documents
      </h2>

      <p className="text-sm text-gray-500 mt-1">
        Manage and process your uploaded documents.
      </p>

      {error && (
        <p className="text-sm text-red-600 bg-red-50 p-3 rounded-lg mt-4">
          {error}
        </p>
      )}

      <div className="space-y-4 mt-5">
        {documents.map((document) => {
          const isProcessing = processingId === document.id;
          const status = document.processing_status?.toLowerCase();

          const isVendorQuotation =
            document.document_type === "vendor_quotation";

          const isVendorConfirmed =
            document.vendor_identification_status?.toLowerCase() ===
            "confirmed";

          return (
            <div
              key={document.id}
              className="rounded-lg border border-gray-200 p-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div className="flex items-center gap-3 min-w-0">
                  <FileText
                    size={22}
                    className="text-gray-500 shrink-0"
                  />

                  <div className="min-w-0">
                    <p className="text-sm font-medium text-gray-800 truncate">
                      {document.original_filename}
                    </p>

                    <p className="text-xs text-gray-500 mt-1">
                      {document.document_type}
                    </p>

                    <div className="flex items-center gap-1.5 mt-2">
                      {getStatusIcon(document.processing_status)}

                      <span className="text-xs text-gray-600 capitalize">
                        {document.processing_status || "uploaded"}
                      </span>
                    </div>
                  </div>
                </div>

                {status !== "completed" && (
                  <button
                    type="button"
                    onClick={() => handleProcess(document.id)}
                    disabled={isProcessing || processingId !== null}
                    className="flex items-center gap-2 rounded-lg bg-gray-900 px-4 py-2 text-sm text-white hover:bg-gray-800 disabled:opacity-50"
                  >
                    {isProcessing ? (
                      <>
                        <Loader2 size={15} className="animate-spin" />
                        Processing...
                      </>
                    ) : (
                      <>
                        <Play size={15} />
                        {status === "failed"
                          ? "Retry Processing"
                          : "Process"}
                      </>
                    )}
                  </button>
                )}
              </div>

              {isVendorQuotation && status === "completed" && (
                <VendorIdentificationPanel
                  document={document}
                  onIdentify={onIdentify}
                  onConfirm={onConfirm}
                />
              )}

              {isVendorQuotation && isVendorConfirmed && (
                <VendorDataPanel
                  document={document}
                  onExtract={onExtract}
                  onNormalize={onNormalize}
                  onFetch={onFetch}
                />
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default DocumentList;
