export function SkeletonCard() {
  return (
    <div className="card p-4 space-y-3">
      <div className="skeleton h-4 w-32" />
      <div className="skeleton h-6 w-48" />
      <div className="grid grid-cols-3 gap-3">
        <div className="skeleton h-12 rounded-lg" />
        <div className="skeleton h-12 rounded-lg" />
        <div className="skeleton h-12 rounded-lg" />
      </div>
    </div>
  );
}

export function SkeletonMap() {
  return (
    <div className="card overflow-hidden">
      <div className="skeleton h-[60vh]" style={{ borderRadius: 0 }} />
      <div className="p-3 space-y-2">
        <div className="skeleton h-4 w-48" />
        <div className="skeleton h-8 w-full" />
      </div>
    </div>
  );
}

export function SkeletonRouteCards() {
  return (
    <div className="grid gap-3 md:grid-cols-3">
      {[0, 1, 2].map((i) => (
        <div key={i} className="card p-4 space-y-3">
          <div className="flex justify-between">
            <div className="skeleton h-5 w-24" />
            <div className="skeleton h-5 w-20 rounded-full" />
          </div>
          <div className="space-y-2">
            {[0, 1, 2, 3].map((j) => (
              <div key={j} className="flex justify-between">
                <div className="skeleton h-3 w-20" />
                <div className="skeleton h-3 w-16" />
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}
