import { useState } from 'react'
import type { StockRow } from '../hooks/useScan'
import SignalBadge from './SignalBadge'

interface Props {
  stocks: StockRow[]
  onSelect: (symbol: string) => void
}

type SortKey = 'timing_indicator' | 'anchored_trend_score' | 'emotion_index' | 'historical_volatility' | 'estimated_return'

function fmt(v: number | null, decimals = 2) {
  return v == null ? '—' : v.toFixed(decimals)
}

function fmtPct(v: number | null) {
  return v == null ? '—' : `${(v * 100).toFixed(1)}%`
}

function signalRowBg(signal: string) {
  if (signal === 'STRONG_BUY') return 'bg-green-950/60'
  if (signal === 'BUY') return 'bg-green-950/30'
  if (signal === 'STRONG_SELL') return 'bg-red-950/60'
  if (signal === 'SELL') return 'bg-red-950/30'
  return ''
}

export default function StockTable({ stocks, onSelect }: Props) {
  const [sortKey, setSortKey] = useState<SortKey>('timing_indicator')
  const [asc, setAsc] = useState(false)
  const [filter, setFilter] = useState('')

  const sorted = [...stocks]
    .filter(s => s.symbol.toLowerCase().includes(filter.toLowerCase()))
    .sort((a, b) => {
      const av = (a[sortKey] ?? -999) as number
      const bv = (b[sortKey] ?? -999) as number
      return asc ? av - bv : bv - av
    })

  const toggleSort = (key: SortKey) => {
    if (key === sortKey) setAsc(a => !a)
    else { setSortKey(key); setAsc(false) }
  }

  const Th = ({ k, label }: { k: SortKey; label: string }) => (
    <th
      className="px-3 py-2 text-left text-xs text-gray-400 cursor-pointer hover:text-gray-200 select-none whitespace-nowrap"
      onClick={() => toggleSort(k)}
    >
      {label} {sortKey === k ? (asc ? '▲' : '▼') : ''}
    </th>
  )

  return (
    <div className="card overflow-x-auto">
      <div className="flex items-center gap-3 mb-3">
        <h2 className="text-sm font-bold text-gray-300">Stock Rankings</h2>
        <input
          className="ml-auto bg-gray-800 border border-gray-700 rounded px-2 py-1 text-xs w-28"
          placeholder="Filter…"
          value={filter}
          onChange={e => setFilter(e.target.value)}
        />
      </div>

      <table className="w-full text-xs border-collapse">
        <thead>
          <tr className="border-b border-gray-700">
            <th className="px-3 py-2 text-left text-xs text-gray-400">Symbol</th>
            <th className="px-3 py-2 text-left text-xs text-gray-400">Signal</th>
            <Th k="timing_indicator" label="Timing" />
            <Th k="anchored_trend_score" label="Anch. Trend" />
            <Th k="emotion_index" label="Emotion" />
            <Th k="historical_volatility" label="Volatility" />
            <Th k="estimated_return" label="Est. Return" />
            <th className="px-3 py-2 text-left text-xs text-gray-400">Date</th>
          </tr>
        </thead>
        <tbody>
          {sorted.map(row => (
            <tr
              key={row.symbol}
              className={`border-b border-gray-800 hover:bg-gray-800 cursor-pointer ${signalRowBg(row.signal)}`}
              onClick={() => onSelect(row.symbol)}
            >
              <td className="px-3 py-1.5 font-bold text-blue-400">{row.symbol}</td>
              <td className="px-3 py-1.5"><SignalBadge signal={row.signal} /></td>
              <td className={`px-3 py-1.5 font-mono ${(row.timing_indicator ?? 0) > 0 ? 'text-green-400' : 'text-red-400'}`}>
                {fmt(row.timing_indicator)}
              </td>
              <td className={`px-3 py-1.5 font-mono ${(row.anchored_trend_score ?? 0) > 0 ? 'text-green-300' : 'text-red-300'}`}>
                {fmt(row.anchored_trend_score)}
              </td>
              <td className={`px-3 py-1.5 font-mono ${(row.emotion_index ?? 0) > 0 ? 'text-orange-400' : 'text-blue-400'}`}>
                {fmt(row.emotion_index)}
              </td>
              <td className="px-3 py-1.5 font-mono text-gray-300">{fmtPct(row.historical_volatility)}</td>
              <td className={`px-3 py-1.5 font-mono ${(row.estimated_return ?? 0) > 0 ? 'text-green-400' : 'text-red-400'}`}>
                {fmtPct(row.estimated_return)}
              </td>
              <td className="px-3 py-1.5 text-gray-500">{row.timestamp}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="text-xs text-gray-600 mt-2">{sorted.length} stocks</div>
    </div>
  )
}
