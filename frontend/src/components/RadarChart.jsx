import {
  Radar,
  RadarChart as RechartsRadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  ResponsiveContainer,
  Legend,
} from 'recharts';

const DIMENSION_LABELS = {
  capital_efficiency: 'Cap Efficiency',
  cash_flow_quality: 'Cash Flow',
  balance_sheet: 'Balance Sheet',
  earnings_predictability: 'Earnings',
  valuation: 'Valuation',
};

export default function StockRadarChart({ dimensions, medians }) {
  if (!dimensions || !medians) return null;

  const data = Object.keys(DIMENSION_LABELS).map(key => ({
    subject: DIMENSION_LABELS[key],
    stock: dimensions[key] ?? 0,
    median: medians[key] ?? 50,
  }));

  return (
    <div className="w-full h-[240px]">
      <ResponsiveContainer width="100%" height="100%">
        <RechartsRadarChart data={data} cx="50%" cy="50%" outerRadius="70%">
          <PolarGrid stroke="#2d3748" />
          <PolarAngleAxis
            dataKey="subject"
            tick={{ fill: '#94a3b8', fontSize: 10 }}
          />
          <PolarRadiusAxis
            angle={90}
            domain={[0, 100]}
            tick={{ fill: '#94a3b8', fontSize: 9 }}
            tickCount={5}
          />
          <Radar
            name="Median"
            dataKey="median"
            stroke="#4a5568"
            fill="#4a5568"
            fillOpacity={0.15}
            strokeWidth={1}
            dot={false}
          />
          <Radar
            name="Stock"
            dataKey="stock"
            stroke="#3b82f6"
            fill="#3b82f6"
            fillOpacity={0.25}
            strokeWidth={2}
            dot={{ r: 3, fill: '#3b82f6' }}
          />
          <Legend
            wrapperStyle={{ fontSize: 11, color: '#94a3b8' }}
          />
        </RechartsRadarChart>
      </ResponsiveContainer>
    </div>
  );
}
