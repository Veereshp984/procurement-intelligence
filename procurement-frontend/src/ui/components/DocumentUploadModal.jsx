
import { useState } from "react";
import { Upload, X, FileText } from "lucide-react";
import useDocuments from "../../hooks/useDocuments";

function DocumentUploadModal({
  isOpen,
  onClose,
  sessionId,
  onUploadSuccess,
}) {
  const [documentType, setDocumentType] = useState("buyer_requirements");
  const [selectedFile, setSelectedFile] = useState(null);
  const [vendorId, setVendorId] = useState("");

  const { addDocument, isLoading, error } = useDocuments();

  if (!isOpen) return null;

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (!selectedFile) return;

    try {
      const uploadedDocument = await addDocument({
        sessionId,
        documentType,
        file: selectedFile,
        vendorId: vendorId ? Number(vendorId) : null,
      });

      onUploadSuccess?.(uploadedDocument);
      onClose();

      setSelectedFile(null);
      setVendorId("");
      setDocumentType("buyer_requirements");
    } catch (err) {
      // The hook already stores and exposes the upload error.
      console.error("Document upload failed:", err);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">

      <div className="w-full max-w-lg rounded-2xl bg-white shadow-xl">

        {/* Header */}
        <div className="flex items-center justify-between border-b border-gray-200 p-5">
          <div>
            <h2 className="text-lg font-semibold text-gray-900">
              Upload Document
            </h2>

            <p className="text-sm text-gray-500 mt-1">
              Upload an RFQ or vendor quotation.
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-2 text-gray-500 hover:bg-gray-100"
          >
            <X size={20} />
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="p-5 space-y-5">

          {/* Document Type */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Document Type
            </label>

            <select
              value={documentType}
              onChange={(event) => setDocumentType(event.target.value)}
              className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-gray-500"
            >
              <option value="buyer_requirements">
                Buyer RFQ / Requirements
              </option>

              <option value="vendor_quotation">
                Vendor Quotation
              </option>
            </select>
          </div>

          {/* Vendor ID */}
          {documentType === "vendor_quotation" && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Vendor ID (Optional)
              </label>

              <input
                type="number"
                min="1"
                value={vendorId}
                onChange={(event) => setVendorId(event.target.value)}
                placeholder="Enter existing vendor ID"
                className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-gray-500"
              />

              <p className="text-xs text-gray-500 mt-1">
                Leave empty if the vendor needs to be identified later.
              </p>
            </div>
          )}

          {/* File Upload */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Select Document
            </label>

            <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-gray-300 p-8 hover:border-gray-500 hover:bg-gray-50 transition-colors">

              <Upload size={28} className="text-gray-500 mb-3" />

              <span className="text-sm font-medium text-gray-700">
                Click to select a file
              </span>

              <span className="text-xs text-gray-500 mt-1">
                PDF or DOCX files only
              </span>

              <input
                type="file"
                accept=".pdf,.docx"
                className="hidden"
                onChange={(event) => {
                  const file = event.target.files?.[0];

                  if (file) {
                    setSelectedFile(file);
                  }
                }}
              />
            </label>

            {selectedFile && (
              <div className="mt-3 flex items-center gap-3 rounded-lg bg-gray-50 p-3">
                <FileText size={20} className="text-gray-500" />

                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium text-gray-800">
                    {selectedFile.name}
                  </p>

                  <p className="text-xs text-gray-500">
                    {(selectedFile.size / 1024).toFixed(1)} KB
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => setSelectedFile(null)}
                  className="text-gray-500 hover:text-red-600"
                >
                  <X size={18} />
                </button>
              </div>
            )}
          </div>

          {/* Error */}
          {error && (
            <p className="rounded-lg bg-red-50 p-3 text-sm text-red-600">
              {error}
            </p>
          )}

          {/* Actions */}
          <div className="flex justify-end gap-3 border-t border-gray-100 pt-4">

            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50"
            >
              Cancel
            </button>

            <button
              type="submit"
              disabled={!selectedFile || isLoading}
              className="rounded-lg bg-gray-900 px-5 py-2 text-sm font-medium text-white hover:bg-gray-800 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {isLoading ? "Uploading..." : "Upload Document"}
            </button>

          </div>
        </form>
      </div>
    </div>
  );
}

export default DocumentUploadModal;
