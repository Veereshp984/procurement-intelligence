
import { useEffect, useState } from "react";
import { Upload, Sparkles, CheckCircle2, FileText } from "lucide-react";

import useRequirements from "../../hooks/useRequirements";
import RequirementReview from "./RequirementReview";

function BuyerRequirementsSection({ sessionId }) {
  const {
    requirements,
    extractedData,
    uploadedFile,
    isLoading,
    error,
    uploadRFQ,
    extractRFQRequirements,
    saveRFQRequirements,
    fetchRequirements,
  } = useRequirements();

  const [selectedFile, setSelectedFile] = useState(null);
  const [successMessage, setSuccessMessage] = useState(null);
  const [actionError, setActionError] = useState(null);

  useEffect(() => {
    if (!sessionId) return;

    fetchRequirements(sessionId).catch(() => {});
  }, [sessionId, fetchRequirements]);

  const handleUpload = async () => {
    if (!selectedFile) return;

    setSuccessMessage(null);
    setActionError(null);

    try {
      await uploadRFQ(sessionId, selectedFile);
      setSuccessMessage("RFQ document uploaded successfully.");
    } catch (err) {
      setActionError(err.message);
    }
  };

  const handleExtraction = async () => {
    setSuccessMessage(null);
    setActionError(null);

    try {
      await extractRFQRequirements(sessionId);
      setSuccessMessage("Requirements extracted successfully.");
    } catch (err) {
      setActionError(err.message);
    }
  };

  const handleSave = async (requirementList) => {
    setActionError(null);
    setSuccessMessage(null);

    try {
      await saveRFQRequirements(sessionId, requirementList);
      setSuccessMessage("Requirements saved successfully.");
      await fetchRequirements(sessionId);
    } catch (err) {
      setActionError(err.message);
      throw err;
    }
  };

  return (
    <div className="mt-6 rounded-xl border border-gray-200 bg-white p-5">

      <div>
        <h2 className="text-lg font-semibold text-gray-900">
          Buyer Requirements
        </h2>

        <p className="mt-1 text-sm text-gray-500">
          Upload an RFQ document and extract requirements using AI.
        </p>
      </div>

      <div className="mt-5 rounded-xl border border-dashed border-gray-300 p-5">

        <div className="flex items-center gap-3">
          <Upload size={22} className="text-gray-500" />

          <div>
            <h3 className="text-sm font-medium text-gray-800">
              Upload Buyer RFQ
            </h3>

            <p className="text-xs text-gray-500 mt-1">
              Supported formats: PDF and DOCX. Maximum size: 15 MB.
            </p>
          </div>
        </div>

        <input
          type="file"
          accept=".pdf,.docx"
          onChange={(event) => {
            setSelectedFile(event.target.files?.[0] || null);
            setSuccessMessage(null);
            setActionError(null);
          }}
          className="mt-4 block w-full text-sm text-gray-600 file:mr-4 file:rounded-lg file:border-0 file:bg-gray-100 file:px-4 file:py-2 file:text-sm file:font-medium file:text-gray-700 hover:file:bg-gray-200"
        />

        {selectedFile && (
          <p className="mt-2 text-xs text-gray-500">
            Selected: {selectedFile.name}
          </p>
        )}

        <button
          type="button"
          onClick={handleUpload}
          disabled={!selectedFile || isLoading}
          className="mt-4 flex items-center gap-2 rounded-lg bg-gray-900 px-4 py-2.5 text-sm font-medium text-white hover:bg-gray-800 disabled:opacity-50"
        >
          <Upload size={16} />
          {isLoading ? "Uploading..." : "Upload RFQ"}
        </button>

      </div>

      {uploadedFile && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-lg bg-gray-50 p-4">

          <div className="flex items-center gap-3">
            <FileText size={20} className="text-gray-500" />

            <div>
              <p className="text-sm font-medium text-gray-800">
                {uploadedFile.filename}
              </p>

              <p className="text-xs text-gray-500">
                {uploadedFile.page_count} pages
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={handleExtraction}
            disabled={isLoading}
            className="flex items-center gap-2 rounded-lg bg-gray-900 px-4 py-2.5 text-sm font-medium text-white hover:bg-gray-800 disabled:opacity-50"
          >
            <Sparkles size={16} />
            {isLoading ? "Extracting..." : "Extract Requirements"}
          </button>

        </div>
      )}

      {(actionError || error) && (
        <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-600">
          {actionError || error}
        </p>
      )}

      {successMessage && (
        <p className="mt-4 rounded-lg bg-green-50 p-3 text-sm text-green-700">
          {successMessage}
        </p>
      )}

      {extractedData && (
        <RequirementReview
          extractedData={extractedData}
          onSave={handleSave}
          isSaving={isLoading}
        />
      )}

      <div className="mt-6 border-t border-gray-100 pt-5">

        <h3 className="font-semibold text-gray-900">
          Saved Requirements
        </h3>

        {requirements.length === 0 ? (
          <p className="mt-3 text-sm text-gray-500">
            No saved requirements found.
          </p>
        ) : (
          <div className="mt-4 space-y-3">
            {requirements.map((requirement) => (
              <div
                key={requirement.id}
                className="flex items-start justify-between gap-3 rounded-lg border border-gray-100 p-3"
              >
                <div>
                  <p className="text-sm font-medium text-gray-800">
                    {requirement.name}
                  </p>

                  <p className="mt-1 text-xs text-gray-500">
                    {requirement.expected_value}
                    {requirement.unit ? ` ${requirement.unit}` : ""}
                  </p>

                  <p className="mt-1 text-xs text-gray-500">
                    {requirement.category} · Weight: {requirement.weight}
                  </p>
                </div>

                <CheckCircle2
                  size={18}
                  className="shrink-0 text-green-600"
                />
              </div>
            ))}
          </div>
        )}

      </div>
    </div>
  );
}

export default BuyerRequirementsSection;
