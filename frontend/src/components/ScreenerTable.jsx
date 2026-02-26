import { useState, useMemo } from 'react';
import MetricCell from './MetricCell';

const DIMENSION_COLS = [
  { key: 'capital_efficiency', label: 'Cap Eff' },
  { key: 'cash_flow_quality', label: 'CF Qual' },
  { key: 'balance_sheet', label: 'Bal Sheet' },
  { key: 'earnings_predictability', label: 'Earn Pred' },
  { key: 'valuation', label: 'Value' },
];

function SkeletonRow() {
  return (
    <tr className="border-b border-border/30">
      {Array.from({ length: 9 }).map((_, i) => (
        <td key={i} className="px-3 py-3">
          <div className="skeleton h-4 w-full rounded" />
        </td>
      ))}
    </tr>
  );
}

function formatMarketCap(v) {
  if (!v) return '--';
  if (v >= 1e12) return `$${(v / 1e12).toFixed(1)}T`;
  if (v >= 1e9) return `$${(v / 1e9).toFixed(0)}B`;
  if (v >= 1e6) return `$${(v / 1e6).toFixed(0)}M`;
  return `$${v.toFixed(0)}`;
}

export default function ScreenerTable({ scores, loading, searchQuery, selectedTicker, onSelect }) {
  const [sortKey, setSortKey] = useState('composite');
  const [sortDir, setSortDir] = useState('desc');

  const handleSort = (key) => {
    if (sortKey === key) {
      setSortDir(d => d === 'desc' ? 'asc' : 'desc');
    } else {
      setSortKey(key);
      setSortDir('desc');
    }
  };

  const filtered = useMemo(() => {
    let list = scores;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      list = list.filter(s =>
        s.ticker.toLowerCase().includes(q) ||
        s.name.toLowerCase().includes(q)
      );
    }
    return list;
  }, [scores, searchQuery]);

  const sorted = useMemo(() => {
    const list = [...filtered];
    list.sort((a, b) => {
      let av, bv;
      if (sortKey === 'composite') {
        av = a.composite ?? 0;
        bv = b.composite ?? 0;
      } else if (sortKey === 'ticker') {
        av = a.ticker;
        bv = b.ticker;
        return sortDir === 'asc' ? av.localeCompare(bv) : bv.localeCompare(av);
      } else if (sortKey === 'name') {
        av = a.name;
        bv = b.name;
        return sortDir === 'asc' ? av.localeCompare(bv) : bv.localeCompare(av);
      } else if (sortKey === 'sector') {
        av = a.sector;
        bv = b.sector;
        return sortDir === 'asc' ? av.localeCompare(bv) : bv.localeCompare(av);
      } else if (sortKey === 'rank') {
        av = a.rank ?? 999;
        bv = b.rank ?? 999;
      } else {
        av = a.dimensions?.[sortKey] ?? 0;
        bv = b.dimensions?.[sortKey] ?? 0;
      }
      return sortDir === 'asc' ? av - bv : bv - av;
    });
    return list;
  }, [filtered, sortKey, sortDir]);

  const SortHeader = ({ label, colKey }) => (
    <th
      className="px-3 py-2.5 text-left text-xs font-medium text-text-secondary uppercase tracking-wider cursor-pointer hover:text-accent transition-colors select-none whitespace-nowrap"
      onClick={() => handleSort(colKey)}
    >
      <div className="flex items-center gap-1">
        {label}
        {sortKey === colKey && (
          <span className="text-accent">{sortDir === 'desc' ? '↓' : '↑'}</span>
        )}
      </div>
    </th>
  );

  return (
    <div className="flex-1 overflow-auto">
      <table className="w-full">
        <thead className="sticky top-0 bg-bg/95 backdrop-blur-sm z-10">
          <tr className="border-b border-border">
            <SortHeader label="#" colKey="rank" />
            <SortHeader label="Ticker" colKey="ticker" />
            <SortHeader label="Company" colKey="name" />
            <SortHeader label="Sector" colKey="sector" />
            <SortHeader label="Composite" colKey="composite" />
            {DIMENSION_COLS.map(d => (
              <SortHeader key={d.key} label={d.label} colKey={d.key} />
            ))}
          </tr>
        </thead>
        <tbody>
          {loading ? (
            Array.from({ length: 15 }).map((_, i) => <SkeletonRow key={i} />)
          ) : sorted.length === 0 ? (
            <tr>
              <td colSpan={9} className="px-3 py-12 text-center text-text-secondary">
                No stocks match your search criteria.
              </td>
            </tr>
          ) : (
            sorted.map((stock) => (
              <tr
                key={stock.ticker}
                onClick={() => onSelect(stock.ticker)}
                className={`border-b border-border/20 cursor-pointer transition-colors hover:bg-accent/5 ${
                  selectedTicker === stock.ticker ? 'bg-accent/10 border-l-2 border-l-accent' : ''
                }`}
              >
                <td className="px-3 py-2.5 text-xs text-text-secondary tabular-nums">{stock.rank}</td>
                <td className="px-3 py-2.5">
                  <span className="text-sm font-semibold text-accent">{stock.ticker}</span>
                </td>
                <td className="px-3 py-2.5 text-sm text-text-primary max-w-[160px] truncate">{stock.name}</td>
                <td className="px-3 py-2.5">
                  <span className="text-xs text-text-secondary bg-bg px-2 py-0.5 rounded-full">{stock.sector}</span>
                </td>
                <td className="px-3 py-2.5 min-w-[140px]">
                  <MetricCell value={stock.composite} showBar={true} />
                </td>
                {DIMENSION_COLS.map(d => (
                  <td key={d.key} className="px-3 py-2.5">
                    <MetricCell value={stock.dimensions?.[d.key]} />
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
