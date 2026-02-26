export default function MetricCell({ value, showBar = false }) {
  if (value === null || value === undefined) {
    return <span className="text-text-secondary/40">--</span>;
  }

  const getColor = (v) => {
    if (v >= 70) return 'text-positive';
    if (v >= 40) return 'text-neutral';
    return 'text-negative';
  };

  const getBgColor = (v) => {
    if (v >= 70) return 'bg-positive/20';
    if (v >= 40) return 'bg-neutral/20';
    return 'bg-negative/20';
  };

  const getBarColor = (v) => {
    if (v >= 70) return 'bg-positive';
    if (v >= 40) return 'bg-neutral';
    return 'bg-negative';
  };

  if (showBar) {
    return (
      <div className="flex items-center gap-2">
        <span className={`text-sm font-semibold tabular-nums ${getColor(value)}`}>
          {value.toFixed(1)}
        </span>
        <div className={`flex-1 h-1.5 rounded-full ${getBgColor(value)}`}>
          <div
            className={`h-full rounded-full transition-all duration-300 ease-out ${getBarColor(value)}`}
            style={{ width: `${Math.min(value, 100)}%` }}
          />
        </div>
      </div>
    );
  }

  return (
    <span className={`text-sm tabular-nums transition-data ${getColor(value)}`}>
      {value.toFixed(1)}
    </span>
  );
}
