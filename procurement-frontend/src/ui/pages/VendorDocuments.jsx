
import DocumentList from "../components/DocumentList";

function VendorDocuments({
  documents,
  onProcess,
  onIdentify,
  onConfirm,
  onExtract,
  onNormalize,
  onFetch,
  isLoading,
  error,
}) {
  return (
    <div>
      <div className="mb-6">
        <h2 className="text-lg font-semibold text-gray-900">
          Vendor Documents
        </h2>

        <p className="mt-1 text-sm text-gray-500">
          Process vendor quotations, identify vendors, and extract
          technical and commercial information.
        </p>
      </div>

      <DocumentList
        documents={documents}
        onProcess={onProcess}
        onIdentify={onIdentify}
        onConfirm={onConfirm}
        onExtract={onExtract}
        onNormalize={onNormalize}
        onFetch={onFetch}
      />

      {error && (
        <p className="mt-3 text-sm text-red-600">{error}</p>
      )}

      {isLoading && (
        <p className="mt-2 text-xs text-gray-500">
          Updating documents...
        </p>
      )}
    </div>
  );
}

export default VendorDocuments;
