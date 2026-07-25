export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="text-center py-12 sm:py-16 px-4 sm:px-6">
      {Icon && (
        <div
          className="w-14 h-14 sm:w-16 sm:h-16 rounded-2xl bg-surface-overlay border border-surface-border
                        flex items-center justify-center mx-auto mb-4 text-gray-600"
        >
          <Icon className="w-7 h-7 sm:w-8 sm:h-8" />
        </div>
      )}
      <p className="text-sm sm:text-base font-medium text-gray-300">{title}</p>
      {description && (
        <p className="text-xs sm:text-sm text-gray-600 mt-2 max-w-sm mx-auto">{description}</p>
      )}
      {action && <div className="mt-6">{action}</div>}
    </div>
  );
}
