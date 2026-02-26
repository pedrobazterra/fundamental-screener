import StockRadarChart from './RadarChart';
import {
  LineChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  YAxis,
} from 'recharts';

const DIMENSION_NAMES = {
  capital_efficiency: 'Capital Efficiency',
  cash_flow_quality: 'Cash Flow Quality',
  balance_sheet: 'Balance Sheet Strength',
  earnings_predictability: 'Earnings Predictability',
  valuation: 'Valuation Discipline',
};

function LoadingSkeleton() {
  return (
    <div className="p-4 flex flex-col gap-4">
      <div className="skeleton h-6 w-48 rounded" />
      <div className="skeleton h-4 w-32 rounded" />
      <div className="skeleton h-[200px] w-full rounded" />
      <div className="skeleton h-20 w-full rounded" />
      <div className="skeleton h-20 w-full rounded" />
    </div>
  );
}

function formatMarketCap(v) {
  if (!v) return '--';
  if (v >= 1e12) return `$${(v / 1e12).toFixed(2)}T`;
  if (v >= 1e9) return `$${(v / 1e9).toFixed(1)}B`;
  return `$${(v / 1e6).toFixed(0)}M`;
}

function formatPrice(v) {
  if (!v) return '--';
  return `$${v.toFixed(2)}`;
}

function PercentileBadge({ value }) {
  if (value === null || value === undefined) return null;
  const color = value >= 70 ? 'bg-positive/20 text-positive' :
                value >= 40 ? 'bg-neutral/20 text-neutral' :
                'bg-negative/20 text-negative';
  return (
    <span className={`text-[10px] font-medium px-1.5 py-0.5 rounded ${color}`}>
      P{Math.round(value)}
    </span>
  );
}

function TrendIcon({ trend }) {
  if (!trend) return null;
  if (trend === 'improved') {
    return (
      <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#22c55e" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
        <polyline points="18 15 12 9 6 15" />
      </svg>
    );
  }
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#ef4444" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="6 9 12 15 18 9" />
    </svg>
  );
}

function Sparkline({ data, color = '#3b82f6' }) {
  if (!data || data.length === 0) return <div className="h-[60px] flex items-center text-xs text-text-secondary/40">No data</div>;

  const filtered = data.filter(d => d.value !== null);
  if (filtered.length < 2) return <div className="h-[60px] flex items-center text-xs text-text-secondary/40">Insufficient data</div>;

  return (
    <div className="h-[60px]">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={filtered}>
          <YAxis hide domain={['auto', 'auto']} />
          <Tooltip
            contentStyle={{
              background: '#1a1d2e',
              border: '1px solid #2d3748',
              borderRadius: '6px',
              fontSize: '11px',
              color: '#f1f5f9',
            }}
            formatter={(value) => [`${value?.toFixed(1)}%`, '']}
            labelFormatter={(label) => label}
          />
          <Line
            type="monotone"
            dataKey="value"
            stroke={color}
            strokeWidth={1.5}
            dot={false}
            activeDot={{ r: 3, fill: color }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export default function StockDetailPanel({ detail, loading, onClose }) {
  if (loading) return <LoadingSkeleton />;
  if (!detail) return null;
  if (detail.error) {
    return (
      <div className="p-4">
        <p className="text-negative text-sm">{detail.error}</p>
      </div>
    );
  }

  const { scores, medians, raw_metrics, time_series } = detail;

  return (
    <div className="p-4 flex flex-col gap-4">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold text-text-primary">{detail.ticker}</h2>
            {scores && (
              <span className={`text-sm font-semibold px-2 py-0.5 rounded ${
                scores.composite >= 70 ? 'bg-positive/20 text-positive' :
                scores.composite >= 40 ? 'bg-neutral/20 text-neutral' :
                'bg-negative/20 text-negative'
              }`}>
                {scores.composite.toFixed(1)}
              </span>
            )}
          </div>
          <p className="text-sm text-text-secondary mt-0.5">{detail.name}</p>
          <div className="flex items-center gap-3 mt-1">
            <span className="text-xs text-text-secondary bg-bg px-2 py-0.5 rounded-full">{detail.sector}</span>
            <span className="text-xs text-text-secondary">{formatPrice(detail.price)}</span>
            <span className="text-xs text-text-secondary">{formatMarketCap(detail.market_cap)}</span>
          </div>
        </div>
        <button
          onClick={onClose}
          className="text-text-secondary hover:text-text-primary transition-colors p-1"
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <line x1="18" y1="6" x2="6" y2="18" />
            <line x1="6" y1="6" x2="18" y2="18" />
          </svg>
        </button>
      </div>

      {/* Radar Chart */}
      <div className="bg-surface rounded-lg p-3">
        <h3 className="text-xs font-medium text-text-secondary uppercase tracking-wider mb-2">Dimension Scores vs Median</h3>
        <StockRadarChart
          dimensions={scores?.dimensions}
          medians={medians}
        />
      </div>

      {/* Metrics Grid */}
      {raw_metrics && Object.entries(raw_metrics).map(([dimKey, metrics]) => (
        <div key={dimKey} className="bg-surface rounded-lg p-3">
          <h3 className="text-xs font-medium text-text-secondary uppercase tracking-wider mb-2">
            {DIMENSION_NAMES[dimKey] || dimKey}
            {scores?.dimensions?.[dimKey] !== undefined && (
              <span className={`ml-2 text-xs font-semibold ${
                scores.dimensions[dimKey] >= 70 ? 'text-positive' :
                scores.dimensions[dimKey] >= 40 ? 'text-neutral' :
                'text-negative'
              }`}>
                {scores.dimensions[dimKey].toFixed(1)}
              </span>
            )}
          </h3>
          <div className="flex flex-col gap-1.5">
            {Object.entries(metrics).map(([metricName, metricData]) => (
              <div key={metricName} className="flex items-center justify-between py-1 border-b border-border/20 last:border-0">
                <span className="text-xs text-text-secondary">{metricName}</span>
                <div className="flex items-center gap-2">
                  <TrendIcon trend={metricData.trend} />
                  <PercentileBadge value={metricData.percentile} />
                  <span className="text-xs font-mono text-text-primary min-w-[60px] text-right">
                    {metricData.value}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      ))}

      {/* Time Series Charts */}
      {time_series && (
        <div className="bg-surface rounded-lg p-3 flex flex-col gap-3">
          <h3 className="text-xs font-medium text-text-secondary uppercase tracking-wider">10-Year Trends</h3>

          <div>
            <span className="text-[10px] text-text-secondary">ROE (%)</span>
            <Sparkline data={time_series.roe} color="#3b82f6" />
          </div>

          <div>
            <span className="text-[10px] text-text-secondary">FCF Margin (%)</span>
            <Sparkline data={time_series.fcf_margin} color="#22c55e" />
          </div>

          <div>
            <span className="text-[10px] text-text-secondary">Revenue Growth (%)</span>
            <Sparkline data={time_series.revenue_growth} color="#eab308" />
          </div>
        </div>
      )}
    </div>
  );
}
