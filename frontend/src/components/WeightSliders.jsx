import { useState } from 'react';

const DIMENSIONS = [
  { key: 'w1', label: 'Capital Efficiency', tooltip: 'Measures how effectively a company generates returns on invested capital via ROIC, ROE, and ROIC vs WACC spread.' },
  { key: 'w2', label: 'Cash Flow Quality', tooltip: 'Evaluates the quality and strength of cash generation through FCF yield, FCF/Net Income ratio, and capex efficiency.' },
  { key: 'w3', label: 'Balance Sheet', tooltip: 'Assesses financial stability using debt/equity, interest coverage, and current ratio metrics.' },
  { key: 'w4', label: 'Earnings Predict.', tooltip: 'Scores consistency of earnings growth, revenue stability, and net margin trends over 10 years.' },
  { key: 'w5', label: 'Valuation', tooltip: 'Identifies value opportunities using FCF yield, EV/EBITDA, and P/E relative to historical averages.' },
];

const PRESETS = [
  { label: 'Balanced', weights: { w1: 25, w2: 25, w3: 20, w4: 20, w5: 10 } },
  { label: 'Quality Focus', weights: { w1: 30, w2: 30, w3: 20, w4: 15, w5: 5 } },
  { label: 'Value Focus', weights: { w1: 20, w2: 25, w3: 20, w4: 10, w5: 25 } },
];

export default function WeightSliders({ weights, onChange }) {
  const [activeTooltip, setActiveTooltip] = useState(null);

  const handleSliderChange = (key, newValue) => {
    const oldValue = weights[key];
    const delta = newValue - oldValue;

    if (delta === 0) return;

    const otherKeys = DIMENSIONS.map(d => d.key).filter(k => k !== key);
    const otherSum = otherKeys.reduce((sum, k) => sum + weights[k], 0);

    const updated = { ...weights, [key]: newValue };

    if (otherSum === 0) {
      // Distribute equally among others
      const each = (100 - newValue) / otherKeys.length;
      otherKeys.forEach(k => { updated[k] = Math.round(each); });
    } else {
      // Distribute proportionally
      const remaining = 100 - newValue;
      let distributed = 0;
      otherKeys.forEach((k, i) => {
        if (i === otherKeys.length - 1) {
          updated[k] = Math.max(0, remaining - distributed);
        } else {
          const proportion = weights[k] / otherSum;
          const val = Math.max(0, Math.round(remaining * proportion));
          updated[k] = val;
          distributed += val;
        }
      });
    }

    onChange(updated);
  };

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <h3 className="text-xs font-medium text-text-secondary uppercase tracking-wider">Weights</h3>
        <span className="text-xs text-text-secondary/60">Sum: {Object.values(weights).reduce((a, b) => a + b, 0)}</span>
      </div>

      {/* Presets */}
      <div className="flex gap-1.5">
        {PRESETS.map(p => (
          <button
            key={p.label}
            onClick={() => onChange(p.weights)}
            className="flex-1 px-2 py-1.5 text-xs font-medium rounded-md bg-bg border border-border hover:border-accent hover:text-accent transition-colors"
          >
            {p.label}
          </button>
        ))}
      </div>

      {/* Sliders */}
      <div className="flex flex-col gap-3">
        {DIMENSIONS.map(dim => (
          <div key={dim.key} className="flex flex-col gap-1">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-1.5 relative">
                <span className="text-xs font-medium text-text-primary">{dim.label}</span>
                <button
                  className="text-text-secondary/50 hover:text-accent transition-colors"
                  onMouseEnter={() => setActiveTooltip(dim.key)}
                  onMouseLeave={() => setActiveTooltip(null)}
                >
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <circle cx="12" cy="12" r="10" />
                    <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3" />
                    <line x1="12" y1="17" x2="12.01" y2="17" />
                  </svg>
                </button>
                {activeTooltip === dim.key && (
                  <div className="absolute left-0 top-5 z-50 w-52 p-2 text-xs text-text-secondary bg-bg border border-border rounded-md shadow-lg">
                    {dim.tooltip}
                  </div>
                )}
              </div>
              <span className="text-xs font-mono text-accent">{weights[dim.key]}%</span>
            </div>
            <input
              type="range"
              min={0}
              max={100}
              value={weights[dim.key]}
              onChange={(e) => handleSliderChange(dim.key, parseInt(e.target.value))}
              className="w-full"
            />
          </div>
        ))}
      </div>
    </div>
  );
}
