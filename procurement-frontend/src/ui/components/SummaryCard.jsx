
function SummaryCard({ title, value, description, icon: Icon }) {
  return (
    <div className="group rounded-2xl border border-gray-200 bg-white p-5 shadow-sm transition-all duration-200 hover:-translate-y-1 hover:border-blue-200 hover:shadow-md">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-gray-500">
            {title}
          </p>

          <h2 className="mt-4 text-3xl font-bold tracking-tight text-gray-900">
            {value}
          </h2>
        </div>

        {Icon && (
          <div className="rounded-xl bg-blue-50 p-3 transition-colors group-hover:bg-blue-100">
            <Icon size={22} className="text-blue-600" />
          </div>
        )}
      </div>

      <div className="mt-4 border-t border-gray-100 pt-3">
        <p className="text-sm text-gray-500">
          {description}
        </p>
      </div>
    </div>
  );
}

export default SummaryCard;
