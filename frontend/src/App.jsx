import { useState, useEffect, useCallback } from 'react';
import WeightSliders from './components/WeightSliders';
import ScreenerTable from './components/ScreenerTable';
import StockDetailPanel from './components/StockDetailPanel';
import { fetchScores, fetchUniverse, fetchStockDetail, refreshData } from './api';

const DEFAULT_WEIGHTS = { w1: 25, w2: 25, w3: 20, w4: 20, w5: 10 };

export default function App() {
  const [weights, setWeights] = useState(DEFAULT_WEIGHTS);
  const [scores, setScores] = useState([]);
  const [sectors, setSectors] = useState([]);
  const [selectedSector, setSelectedSector] = useState('');
  const [selectedTicker, setSelectedTicker] = useState(null);
  const [stockDetail, setStockDetail] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const loadScores = useCallback(async (w, sector) => {
    try {
      const data = await fetchScores(w, sector);
      setScores(data.scores || []);
      setLastUpdated(data.last_updated);
    } catch (err) {
      console.error('Failed to load scores:', err);
    }
  }, []);

  // Initial load
  useEffect(() => {
    async function init() {
      setLoading(true);
      try {
        const [scoresData, universeData] = await Promise.all([
          fetchScores(DEFAULT_WEIGHTS),
          fetchUniverse(),
        ]);
        setScores(scoresData.scores || []);
        setLastUpdated(scoresData.last_updated);

        const uniqueSectors = [...new Set(universeData.universe.map(u => u.sector))].sort();
        setSectors(uniqueSectors);
      } catch (err) {
        console.error('Failed to initialize:', err);
      } finally {
        setLoading(false);
      }
    }
    init();
  }, []);

  // Re-fetch when weights or sector change
  useEffect(() => {
    if (!loading) {
      loadScores(weights, selectedSector);
    }
  }, [weights, selectedSector, loadScores, loading]);

  const handleTickerSelect = async (ticker) => {
    setSelectedTicker(ticker);
    setDetailLoading(true);
    try {
      const detail = await fetchStockDetail(ticker);
      setStockDetail(detail);
    } catch (err) {
      console.error('Failed to load stock detail:', err);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      await refreshData();
      await loadScores(weights, selectedSector);
    } catch (err) {
      console.error('Failed to refresh:', err);
    } finally {
      setRefreshing(false);
    }
  };

  const formatTimestamp = (ts) => {
    if (!ts) return 'N/A';
    const d = new Date(ts * 1000);
    return d.toLocaleString();
  };

  return (
    <div className="h-screen flex flex-col overflow-hidden">
      {/* Header */}
      <header className="flex-shrink-0 border-b border-border px-6 py-3 flex items-center justify-between bg-surface">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 bg-accent rounded-lg flex items-center justify-center">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
            </svg>
          </div>
          <h1 className="text-lg font-semibold text-text-primary">Fundamental Quality Screener</h1>
        </div>
        <div className="flex items-center gap-4 text-sm text-text-secondary">
          <span>Last updated: {formatTimestamp(lastUpdated)}</span>
          <button
            onClick={handleRefresh}
            disabled={refreshing}
            className="px-3 py-1.5 bg-accent/20 text-accent rounded-md hover:bg-accent/30 transition-colors disabled:opacity-50 text-xs font-medium"
          >
            {refreshing ? 'Refreshing...' : 'Refresh Data'}
          </button>
        </div>
      </header>

      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Sidebar */}
        <aside className="w-[280px] flex-shrink-0 border-r border-border bg-surface/50 overflow-y-auto p-4 flex flex-col gap-4">
          {/* Sector Filter */}
          <div>
            <label className="block text-xs font-medium text-text-secondary mb-1.5 uppercase tracking-wider">Sector</label>
            <select
              value={selectedSector}
              onChange={(e) => setSelectedSector(e.target.value)}
              className="w-full bg-bg border border-border rounded-md px-3 py-2 text-sm text-text-primary focus:outline-none focus:border-accent"
            >
              <option value="">All Sectors</option>
              {sectors.map(s => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>

          {/* Search */}
          <div>
            <label className="block text-xs font-medium text-text-secondary mb-1.5 uppercase tracking-wider">Search</label>
            <input
              type="text"
              placeholder="Ticker or company name..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full bg-bg border border-border rounded-md px-3 py-2 text-sm text-text-primary placeholder-text-secondary/50 focus:outline-none focus:border-accent"
            />
          </div>

          {/* Weight Sliders */}
          <WeightSliders weights={weights} onChange={setWeights} />
        </aside>

        {/* Center — Rankings Table */}
        <main className="flex-1 overflow-hidden flex flex-col">
          <ScreenerTable
            scores={scores}
            loading={loading}
            searchQuery={searchQuery}
            selectedTicker={selectedTicker}
            onSelect={handleTickerSelect}
          />
        </main>

        {/* Right Panel — Stock Detail */}
        {selectedTicker && (
          <aside className="w-[380px] flex-shrink-0 border-l border-border overflow-y-auto bg-surface/30">
            <StockDetailPanel
              detail={stockDetail}
              loading={detailLoading}
              onClose={() => { setSelectedTicker(null); setStockDetail(null); }}
            />
          </aside>
        )}
      </div>
    </div>
  );
}
