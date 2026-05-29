import { useState, useEffect } from 'react'
import { api } from '../api/client'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'

interface PortfolioResult {
  weights: Record<string, number>
  anchored_trends: Record<string, number>
  volatilities: Record<string, number>
  estimated_returns: Record<string, number>
  portfolio_return: number
  portfolio_risk: number
  sharpe_ratio: number
  timestamp: string
}

function pct(v: number | undefined) {
  return v != null ? `${(v * 100).toFixed(1)}%` : '—'
}

export default function PortfolioView() {
  const [data, setData] = useState<PortfolioResult | null>(null)
  const [loading, setLoading] = useState(false)

  const load = () => {
    setLoading(true)
    api.portfolio()
      .then(res => setData(res.data))
      .catch(() => setData(null))
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [])

  if (loading) return <div className="card text-gray-500 text-sm py-8 text-center">Optimizing portfolio…</div>
  if (!data) return (
    <div className="card text-center py-8">
      <div className="text-gray-500 text-sm mb-3">No portfolio data. Run a scan first.</div>
      <button onClick={load} className="bg-blue-700 hover:bg-blue-600 text-white text-xs px-3 py-1.5 rounded">Optimize</button>
    </div>
  )

  const symbols = Object.keys(data.weights).sort((a, b) => data.weights[b] - data.weights[a])
  const chartData = symbols.map(s => ({
    symbol: s,
    weight: +(data.weights[s] * 100).toFixed(1),
    anchored_trend: data.anchored_trends[s],
    volatility: data.volatilities[s],
    est_return: data.estimated_returns[s],
  }))

  return (
    <div className="card space-y-5">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-bold text-gray-300">⚖️ Optimized TET Portfolio</h2>
        <button onClick={load} className="text-xs bg-gray-700 hover:bg-gray-600 px-2 py-1 rounded">
          Refresh
        </button>
      </div>

      {/* Portfolio-level metrics */}
      <div className="grid grid-cols-3 gap-3">
        {[
          { label: 'Est. Return', value: pct(data.portfolio_return), color: data.portfolio_return > 0 ? 'text-green-400' : 'text-red-400' },
          { label: 'Portfolio Risk', value: pct(data.portfolio_risk), color: 'text-yellow-400' },
          { label: 'Sharpe Ratio', value: data.sharpe_ratio.toFixed(2), color: 'text-blue-400' },
        ].map(({ label, value, color }) => (
          <div key={label} className="bg-gray-800 rounded p-3 text-center">
            <div className={`text-lg font-bold font-mono ${color}`}>{value}</div>
            <div className="text-xs text-gray-500">{label}</div>
          </div>
        ))}
      </div>

      {/* Weight bar chart */}
      <div style={{ height: Math.max(200, chartData.length * 36) }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} layout="vertical" margin={{ left: 10, right: 60 }}>
            <XAxis type="number" domain={[0, 35]} unit="%" tick={{ fill: '#9ca3af', fontSize: 10 }} />
            <YAxis type="category" dataKey="symbol" tick={{ fill: '#60a5fa', fontSize: 11, fontWeight: 'bold' }} width={48} />
            <Tooltip
              formatter={(v, _name, props) => {
                const s = props.payload
                return [`${v}%  ATS=${(s.anchored_trend * 100).toFixed(0)}%  Vol=${(s.volatility * 100).toFixed(1)}%  Est.R=${(s.est_return * 100).toFixed(1)}%`]
              }}
              contentStyle={{ backgroundColor: '#111827', border: '1px solid #374151', fontSize: 11 }}
            />
            <Bar dataKey="weight" radius={[0, 4, 4, 0]}>
              {chartData.map((entry, i) => (
                <Cell key={i} fill={entry.weight > 0.1 ? '#16a34a' : '#374151'} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-xs border-collapse">
          <thead>
            <tr className="border-b border-gray-700">
              {['Ticker', 'Anch. Trend', 'Volatility', 'Est. Return', 'Weight'].map(h => (
                <th key={h} className="px-2 py-1.5 text-left text-gray-400">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {symbols.map(s => (
              <tr key={s} className="border-b border-gray-800">
                <td className="px-2 py-1 font-bold text-blue-400">{s}</td>
                <td className="px-2 py-1 font-mono">{pct(data.anchored_trends[s])}</td>
                <td className="px-2 py-1 font-mono">{pct(data.volatilities[s])}</td>
                <td className={`px-2 py-1 font-mono ${data.estimated_returns[s] > 0 ? 'text-green-400' : 'text-red-400'}`}>
                  {pct(data.estimated_returns[s])}
                </td>
                <td className="px-2 py-1 font-mono font-bold">{pct(data.weights[s])}</td>
              </tr>
            ))}
            <tr className="border-t border-gray-600 font-bold">
              <td className="px-2 py-1.5 text-gray-300" colSpan={2}>Optimized Portfolio</td>
              <td className="px-2 py-1.5 font-mono">{pct(data.portfolio_risk)}</td>
              <td className={`px-2 py-1.5 font-mono ${data.portfolio_return > 0 ? 'text-green-400' : 'text-red-400'}`}>
                {pct(data.portfolio_return)}
              </td>
              <td className="px-2 py-1.5 font-mono">100.0%</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  )
}
