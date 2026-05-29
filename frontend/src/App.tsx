import { useState } from 'react'
import { useScan } from './hooks/useScan'
import MarketSummaryCard from './components/MarketSummary'
import StockTable from './components/StockTable'
import TETScatterChart from './components/TETScatterChart'
import StockDetail from './components/StockDetail'
import PortfolioView from './components/PortfolioView'
import { RefreshCw, BarChart2, Table, TrendingUp, Anchor } from 'lucide-react'

type View = 'scanner' | 'chart' | 'portfolio'

const UNIVERSES = ['dow30', 'nasdaq100', 'sp500tech', 'energy']

export default function App() {
  const { loading, stocks, summary, error, scan } = useScan()
  const [view, setView] = useState<View>('scanner')
  const [selectedSymbol, setSelectedSymbol] = useState<string | null>(null)
  const [universe, setUniverse] = useState('dow30')

  const handleScan = (forceRefresh = false) => {
    scan(universe, forceRefresh)
    setSelectedSymbol(null)
  }

  const NavBtn = ({
    id, label, icon: Icon,
  }: { id: View; label: string; icon: React.ElementType }) => (
    <button
      onClick={() => setView(id)}
      className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium transition-colors
        ${view === id ? 'bg-blue-700 text-white' : 'text-gray-400 hover:text-gray-200 hover:bg-gray-800'}`}
    >
      <Icon size={14} />
      {label}
    </button>
  )

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100">
      {/* Header */}
      <header className="border-b border-gray-800 px-4 py-3 flex items-center gap-4">
        <div className="flex items-center gap-2">
          <Anchor size={20} className="text-blue-400" />
          <span className="font-bold text-lg tracking-tight">TET</span>
          <span className="text-gray-500 text-sm">Trend·Emotion·Timing</span>
          <span className="text-xs text-gray-600 ml-1">US Stocks</span>
        </div>

        <div className="ml-auto flex items-center gap-2">
          <select
            value={universe}
            onChange={e => setUniverse(e.target.value)}
            className="bg-gray-800 border border-gray-700 text-xs rounded px-2 py-1"
          >
            {UNIVERSES.map(u => (
              <option key={u} value={u}>{u}</option>
            ))}
          </select>

          <button
            onClick={() => handleScan(false)}
            disabled={loading}
            className="flex items-center gap-1.5 bg-blue-700 hover:bg-blue-600 disabled:opacity-50 text-white text-xs px-3 py-1.5 rounded transition-colors"
          >
            <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
            {loading ? 'Scanning…' : 'Scan'}
          </button>

          <button
            onClick={() => handleScan(true)}
            disabled={loading}
            className="text-xs text-gray-400 hover:text-gray-200 px-2 py-1.5 rounded hover:bg-gray-800"
            title="Force re-download all price data"
          >
            Force refresh
          </button>
        </div>
      </header>

      <main className="p-4 max-w-[1600px] mx-auto space-y-4">
        {/* Error */}
        {error && (
          <div className="bg-red-950 border border-red-700 rounded-lg p-3 text-red-300 text-sm">
            ⚠ {error}
          </div>
        )}

        {/* Market summary */}
        {summary && <MarketSummaryCard summary={summary} />}

        {/* Empty state */}
        {!loading && stocks.length === 0 && !error && (
          <div className="card text-center py-16">
            <Anchor size={40} className="text-gray-700 mx-auto mb-3" />
            <p className="text-gray-500 text-sm mb-4">
              Click <strong>Scan</strong> to run TET analysis on the selected universe.
            </p>
            <p className="text-gray-600 text-xs">
              First scan downloads ~900 days of price history — may take 1–2 minutes.
            </p>
          </div>
        )}

        {stocks.length > 0 && (
          <>
            {/* Navigation */}
            <div className="flex gap-2">
              <NavBtn id="scanner" label="Rankings" icon={Table} />
              <NavBtn id="chart" label="TET Chart" icon={TrendingUp} />
              <NavBtn id="portfolio" label="Portfolio" icon={BarChart2} />
            </div>

            {/* Scanner view */}
            {view === 'scanner' && (
              <div className="space-y-4">
                <StockTable stocks={stocks} onSelect={setSelectedSymbol} />
                {selectedSymbol && (
                  <StockDetail
                    symbol={selectedSymbol}
                    onClose={() => setSelectedSymbol(null)}
                  />
                )}
              </div>
            )}

            {/* TET scatter chart view */}
            {view === 'chart' && (
              <div className="space-y-4">
                <TETScatterChart stocks={stocks} />
                {/* Server-rendered chart as backup */}
                <details className="card">
                  <summary className="text-xs text-gray-400 cursor-pointer">
                    Server-rendered chart (Python / matplotlib)
                  </summary>
                  <img
                    src="/api/tet-chart"
                    alt="TET Chart (server)"
                    className="w-full rounded mt-3 border border-gray-700"
                  />
                </details>
              </div>
            )}

            {/* Portfolio view */}
            {view === 'portfolio' && <PortfolioView />}
          </>
        )}
      </main>

      <footer className="border-t border-gray-800 px-4 py-3 text-center text-xs text-gray-600">
        Based on <em>Trend–Emotion–Timing</em> by Dr. Oliver Reiss, CFTe, MFTA (NAAIM Founders Award 2025)
      </footer>
    </div>
  )
}
