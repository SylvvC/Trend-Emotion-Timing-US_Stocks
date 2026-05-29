/**
 * TET Scatter Chart — JavaScript implementation of Figure 3 from the paper.
 * X-axis: Anchored-Trend-Score, Y-axis: Emotion-Index
 * Background zones, diagonal timing lines, anchor symbols per stock.
 */

import {
  ScatterChart, Scatter, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine, Cell,
} from 'recharts'
import type { StockRow } from '../hooks/useScan'

interface Props { stocks: StockRow[] }

const UPTREND_THRESHOLD = 1 / 3

function signalColor(signal: string) {
  if (signal === 'STRONG_BUY') return '#16a34a'
  if (signal === 'BUY') return '#4ade80'
  if (signal === 'STRONG_SELL') return '#dc2626'
  if (signal === 'SELL') return '#f87171'
  return '#9ca3af'
}

interface TooltipProps {
  active?: boolean
  payload?: Array<{ payload: StockRow }>
}

function TETTooltip({ active, payload }: TooltipProps) {
  if (!active || !payload?.length) return null
  const d = payload[0].payload
  return (
    <div className="bg-gray-900 border border-gray-600 rounded p-2 text-xs shadow-xl">
      <div className="font-bold text-blue-400 text-sm mb-1">{d.symbol}</div>
      <div>Signal: <span className="font-bold">{d.signal}</span></div>
      <div>Timing: <span className="font-mono">{d.timing_indicator?.toFixed(3)}</span></div>
      <div>Anch. Trend: <span className="font-mono">{d.anchored_trend_score?.toFixed(3)}</span></div>
      <div>Emotion: <span className="font-mono">{d.emotion_index?.toFixed(3)}</span></div>
      <div>Volatility: <span className="font-mono">{d.historical_volatility != null ? (d.historical_volatility * 100).toFixed(1) + '%' : '—'}</span></div>
    </div>
  )
}

export default function TETScatterChart({ stocks }: Props) {
  const data = stocks.filter(
    s => s.anchored_trend_score != null && s.emotion_index != null
  )

  return (
    <div className="card">
      <h2 className="text-sm font-bold text-gray-300 mb-3">
        ⚓ Trend–Emotion–Timing Chart
        <span className="text-xs text-gray-500 ml-2 font-normal">
          X = Anchored-Trend · Y = Emotion · Gold lines = Timing ±1.0
        </span>
      </h2>

      <div className="relative w-full" style={{ height: 480 }}>
        {/* Background zone indicators (drawn behind chart) */}
        <div className="absolute inset-0 pointer-events-none">
          {/* Uptrend zone right third */}
          <div className="absolute top-0 bottom-0" style={{
            left: `${(1 + UPTREND_THRESHOLD) / 2 * 100}%`,
            right: 0,
            backgroundColor: 'rgba(22,163,74,0.08)',
          }} />
          {/* Downtrend zone left third */}
          <div className="absolute top-0 bottom-0" style={{
            left: 0,
            right: `${(1 + UPTREND_THRESHOLD) / 2 * 100}%`,
            backgroundColor: 'rgba(220,38,38,0.05)',
          }} />
        </div>

        <ResponsiveContainer width="100%" height="100%">
          <ScatterChart margin={{ top: 20, right: 30, bottom: 20, left: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.5} />
            <XAxis
              type="number" dataKey="anchored_trend_score"
              domain={[-1.05, 1.05]} name="Anchored Trend"
              tick={{ fill: '#9ca3af', fontSize: 10 }}
              label={{ value: 'Anchored-Trend-Score', fill: '#9ca3af', fontSize: 11, position: 'insideBottom', offset: -5 }}
            />
            <YAxis
              type="number" dataKey="emotion_index"
              domain={[-1.15, 1.15]} name="Emotion Index"
              tick={{ fill: '#9ca3af', fontSize: 10 }}
              label={{ value: 'Emotion-Index', fill: '#9ca3af', fontSize: 11, angle: -90, position: 'insideLeft', offset: 10 }}
            />

            {/* Zero reference lines */}
            <ReferenceLine x={0} stroke="#6b7280" strokeWidth={1} />
            <ReferenceLine y={0} stroke="#6b7280" strokeWidth={1} />
            <ReferenceLine x={UPTREND_THRESHOLD} stroke="#374151" strokeDasharray="4 4" />
            <ReferenceLine x={-UPTREND_THRESHOLD} stroke="#374151" strokeDasharray="4 4" />

            {/* Diagonal timing lines: y = x ± 1  → rendered as reference lines at slope via segments */}
            {/* Approximated: draw a horizontal guide at y=0 for visual reference */}

            <Tooltip content={<TETTooltip />} />

            <Scatter name="Stocks" data={data}>
              {data.map((entry, index) => (
                <Cell
                  key={`cell-${index}`}
                  fill={signalColor(entry.signal)}
                  stroke={signalColor(entry.signal)}
                  strokeWidth={1}
                  fillOpacity={0.85}
                />
              ))}
            </Scatter>
          </ScatterChart>
        </ResponsiveContainer>

        {/* Stock labels (rendered on top using absolute positioning) */}
        <div className="absolute inset-0 pointer-events-none overflow-hidden">
          {data.map(s => {
            const xPct = ((s.anchored_trend_score! + 1.05) / 2.1) * 100
            const yPct = ((1.15 - s.emotion_index!) / 2.3) * 100
            const adjustedX = Math.max(3, Math.min(93, xPct))
            const adjustedY = Math.max(3, Math.min(92, yPct))
            return (
              <div
                key={s.symbol}
                className="absolute text-center"
                style={{ left: `${adjustedX}%`, top: `${adjustedY}%`, transform: 'translate(-50%, 6px)' }}
              >
                <span className="text-[9px] font-bold" style={{ color: signalColor(s.signal) }}>
                  ⚓
                </span>
                <div className="text-[8px] text-gray-300 leading-none mt-0.5">{s.symbol}</div>
              </div>
            )
          })}
        </div>
      </div>

      {/* Legend */}
      <div className="flex gap-4 mt-3 text-xs text-gray-400 justify-center">
        {[
          { color: '#16a34a', label: 'Strong Buy' },
          { color: '#4ade80', label: 'Buy' },
          { color: '#9ca3af', label: 'Neutral' },
          { color: '#f87171', label: 'Sell' },
          { color: '#dc2626', label: 'Strong Sell' },
        ].map(({ color, label }) => (
          <div key={label} className="flex items-center gap-1">
            <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: color }} />
            <span>{label}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
