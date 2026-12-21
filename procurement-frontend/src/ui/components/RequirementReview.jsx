import { useEffect, useState } from "react";
import { Save, Trash2, AlertCircle } from "lucide-react";

function RequirementReview({
  extractedData,
  onSave,
  isSaving = false,
}) {
  const [requirements, setRequirements] = useState([]);

  useEffect(() => {
    setRequirements(extractedData?.requirements || []);
  }, [extractedData]);

  if (!extractedData) return null;

  const missingInformation =
    extractedData.missing_information || [];

  const updateRequirement = (index, field, value) => {
    setRequirements((prev) =>
      prev.map((requirement, i) =>
        i === index
          ? { ...requirement, [field]: value }
          : requirement
      )
    );
  };

  const removeRequirement = (index) => {
    setRequirements((prev) =>
      prev.filter((_, i) => i !== index)
    );
  };

  const handleSave = async () => {
    const invalidRequirement = requirements.some(
      (requirement) =>
        !requirement.name?.trim() ||
        !requirement.category?.trim() ||
        !requirement.expected_value?.trim() ||
        Number(requirement.weight) <= 0
    );

    if (invalidRequirement || requirements.length === 0) {
      return;
    }

    const payload = requirements.map((requirement) => ({
        id: requirement.id,
        name: requirement.name,
        description: requirement.description || null,
        category: requirement.category,

        concept: requirement.concept || null,
        value_type: requirement.value_type || "text",
        comparison_method: requirement.comparison_method || "semantic_text",

        operator: requirement.operator || null,
        expected_value: requirement.expected_value,
        expected_value_data: requirement.expected_value_data || null,
        unit: requirement.unit || null,

        is_mandatory: requirement.is_mandatory,
        weight: Number(requirement.weight),
        evidence_required: requirement.evidence_required ?? true,
      }));

      await onSave(payload);
    };

  return (
    <div className="mt-6 rounded-xl border border-gray-200 bg-white p-5">

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">
            AI Extracted Requirements
          </h2>

          <p className="mt-1 text-sm text-gray-500">
            Review and edit the extracted requirements before saving.
          </p>
        </div>

        <span className="rounded-full bg-gray-100 px-3 py-1 text-sm text-gray-700">
          {requirements.length} Requirements
        </span>
      </div>

      {missingInformation.length > 0 && (
        <div className="mt-5 rounded-lg border border-amber-200 bg-amber-50 p-4">
          <div className="flex items-center gap-2">
            <AlertCircle size={18} className="text-amber-600" />

            <h3 className="font-medium text-amber-800">
              Missing Information
            </h3>
          </div>

          <ul className="mt-2 list-disc space-y-1 pl-6 text-sm text-amber-800">
            {missingInformation.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="mt-5 space-y-5">
        {requirements.map((requirement, index) => (
          <div
            key={index}
            className="rounded-xl border border-gray-200 p-4"
          >
            <div className="flex items-center justify-between gap-3">
              <h3 className="font-medium text-gray-900">
                Requirement {index + 1}
              </h3>

              <button
                type="button"
                onClick={() => removeRequirement(index)}
                className="rounded-lg p-2 text-gray-400 hover:bg-red-50 hover:text-red-600"
                title="Remove requirement"
              >
                <Trash2 size={17} />
              </button>
            </div>

            <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">

              <div>
                <label className="mb-1 block text-sm text-gray-600">
                  Requirement Name
                </label>

                <input
                  value={requirement.name || ""}
                  onChange={(event) =>
                    updateRequirement(index, "name", event.target.value)
                  }
                  className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm outline-none focus:border-gray-500"
                />
              </div>

              <div>
                <label className="mb-1 block text-sm text-gray-600">
                  Category
                </label>

                <input
                  value={requirement.category || ""}
                  onChange={(event) =>
                    updateRequirement(index, "category", event.target.value)
                  }
                  className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm outline-none focus:border-gray-500"
                />
              </div>

              <div>
                <label className="mb-1 block text-sm text-gray-600">
                  Expected Value
                </label>

                <input
                  value={requirement.expected_value || ""}
                  onChange={(event) =>
                    updateRequirement(index, "expected_value", event.target.value)
                  }
                  className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm outline-none focus:border-gray-500"
                />
              </div>

              <div>
                <label className="mb-1 block text-sm text-gray-600">
                  Operator
                </label>

                <select
                  value={requirement.operator || ""}
                  onChange={(event) =>
                    updateRequirement(index, "operator", event.target.value)
                  }
                  className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm outline-none focus:border-gray-500"
                >
                  <option value="">Not specified</option>
                  <option value="==">Equal to (==)</option>
                  <option value=">=">Greater than or equal (≥)</option>
                  <option value="<=">Less than or equal (≤)</option>
                  <option value=">">Greater than (&gt;)</option>
                  <option value="<">Less than (&lt;)</option>
                  <option value="semantic_equivalent">Semantic equivalent</option>
                </select>
              </div>

              <div>
                <label className="mb-1 block text-sm text-gray-600">
                  Unit
                </label>

                <input
                  value={requirement.unit || ""}
                  onChange={(event) =>
                    updateRequirement(index, "unit", event.target.value)
                  }
                  className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm outline-none focus:border-gray-500"
                />
              </div>

              <div>
                <label className="mb-1 block text-sm text-gray-600">
                  Weight
                </label>

                <input
                  type="number"
                  min="0.1"
                  step="0.1"
                  value={requirement.weight}
                  onChange={(event) =>
                    updateRequirement(index, "weight", event.target.value)
                  }
                  className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm outline-none focus:border-gray-500"
                />
              </div>

              <div className="md:col-span-2">
                <label className="mb-1 block text-sm text-gray-600">
                  Description
                </label>

                <textarea
                  rows={2}
                  value={requirement.description || ""}
                  onChange={(event) =>
                    updateRequirement(index, "description", event.target.value)
                  }
                  className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm outline-none focus:border-gray-500"
                />
              </div>

            </div>

            <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-gray-100 pt-3">

              <label className="flex items-center gap-2 text-sm text-gray-700">
                <input
                  type="checkbox"
                  checked={Boolean(requirement.is_mandatory)}
                  onChange={(event) =>
                    updateRequirement(
                      index,
                      "is_mandatory",
                      event.target.checked
                    )
                  }
                  className="accent-gray-900"
                />

                Mandatory Requirement
              </label>

              <div className="text-xs text-gray-500">
                {requirement.page_number
                  ? `Page ${requirement.page_number}`
                  : ""}
              </div>

            </div>

            {requirement.evidence_text && (
              <div className="mt-3 rounded-lg bg-gray-50 p-3">
                <p className="text-xs font-medium text-gray-500">
                  Source Evidence
                </p>

                <p className="mt-1 text-sm text-gray-600">
                  {requirement.evidence_text}
                </p>
              </div>
            )}

          </div>
        ))}
      </div>

      <div className="mt-5 flex justify-end border-t border-gray-100 pt-4">
        <button
          type="button"
          onClick={handleSave}
          disabled={isSaving || requirements.length === 0}
          className="flex items-center gap-2 rounded-lg bg-gray-900 px-5 py-2.5 text-sm font-medium text-white hover:bg-gray-800 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Save size={16} />

          {isSaving ? "Saving..." : "Save Requirements"}
        </button>
      </div>

    </div>
  );
}

export default RequirementReview;
