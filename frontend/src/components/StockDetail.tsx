/**
 * StockDetail — shows time-series chart (PNG from server) + metrics for one stock.
 */
import { useState, useEffect } from 'react'
import { api } from '../api/client'
import SignalBadge from './SignalBadge'
import { X } from 'lucide-react'

interface Props {
  symbol: string
  onClose: () => void
}

interface StockData {
  symbol: string
  timestamp: string
  trend_score: number | null
  anchored_trend_score: number | null
  emotion_index: number | null
  timing_indicator: number | null
  historical_volatility: number | null
  estimated_return: number | null
  signal: string
}

function Metric({ label, value, color = 'text-gray-200' }: { label: string; value: string; color?: string }) {
  return (
    <div className="bg-gray-800 rounded p-2 text-center">
      <div className={`text-base font-bold font-mono ${color}`}>{value}</div>
      <div className="text-xs text-gray-500">{label}</div>
    </div>
  )
}

function metricColor(v: number | null) {
  if (v == null) return 'text-gray-400'
  return v > 0 ? 'text-green-400' : 'text-red-400'
}

export default function StockDetail({ symbol, onClose }: Props) {
  const [data, setData] = useState<StockData | null>(null)
  const [loading, setLoading] = useState(true)
  const [imgKey, setImgKey] = useState(Date.now())

  useEffect(() => {
    setLoading(true)
    api.stock(symbol, false)
      .then(res => setData(res.data))
      .catch(() => setData(null))
      .finally(() => setLoading(false))
  }, [symbol])

  return (
    <div className="card relative">
      <button
        onClick={onClose}
        className="absolute top-3 right-3 text-gray-500 hover:text-gray-200"
      >
        <X size={16} />
      </button>

      <div className="flex items-center gap-3 mb-4">
        <h2 className="text-xl font-bold text-blue-400">{symbol}</h2>
        {data && <SignalBadge signal={data.signal} />}
        {data && <span className="text-xs text-gray-500">{data.timestamp}</span>}
      </div>

      {loading && <div className="text-gray-500 text-sm py-8 text-center">Loading…</div>}

      {data && !loading && (
        <>
          <div className="grid grid-cols-3 sm:grid-cols-6 gap-2 mb-4">
            <Metric label="Timing" value={data.timing_indicator?.toFixed(3) ?? '—'} color={metricColor(data.timing_indicator)} />
            <Metric label="Anch. Trend" value={data.anchored_trend_score?.toFixed(3) ?? '—'} color={metricColor(data.anchored_trend_score)} />
            <Metric label="Emotion" value={data.emotion_index?.toFixed(3) ?? '—'} color={metricColor(data.emotion_index)} />
            <Metric label="Trend Score" value={data.trend_score?.toFixed(3) ?? '—'} color={metricColor(data.trend_score)} />
            <Metric label="Volatility" value={data.historical_volatility != null ? `${(data.historical_volatility * 100).toFixed(1)}%` : '—'} />
            <Metric label="Est. Return" value={data.estimated_return != null ? `${(data.estimated_return * 100).toFixed(1)}%` : '—'} color={metricColor(data.estimated_return)} />
          </div>

          {/* Time-series chart from server (avoids re-implementing in JS) */}
          <div className="text-xs text-gray-500 mb-2">Time-series chart (fetched from server)</div>
          <img
            key={imgKey}
            src={api.stockChartUrl(symbol)}
            alt={`${symbol} TET chart`}
            className="w-full rounded border border-gray-700"
            onError={() => setImgKey(Date.now())}
          />
        </>
      )}
    </div>
  )
}
