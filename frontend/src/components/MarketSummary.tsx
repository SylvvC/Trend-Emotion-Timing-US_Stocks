import type { MarketSummary } from '../hooks/useScan'

interface Props { summary: MarketSummary }

function Stat({ label, value, color = 'text-gray-100' }: { label: string; value: string | number; color?: string }) {
  return (
    <div className="text-center">
      <div className={`text-xl font-bold ${color}`}>{value}</div>
      <div className="text-xs text-gray-500 mt-0.5">{label}</div>
    </div>
  )
}

export default function MarketSummaryCard({ summary }: Props) {
  return (
    <div className="card grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-4">
      <Stat label="Universe" value={summary.universe_size} />
      <Stat label="Analyzed" value={summary.analyzed} />
      <Stat label="Strong Buy" value={summary.strong_buy} color="text-green-400" />
      <Stat label="Buy" value={summary.buy} color="text-green-600" />
      <Stat label="Neutral" value={summary.neutral} color="text-gray-500" />
      <Stat label="Sell" value={summary.sell} color="text-red-600" />
      <Stat label="Strong Sell" value={summary.strong_sell} color="text-red-400" />
      <Stat label="Up-trend %" value={`${summary.uptrend_pct?.toFixed(1)}%`} color="text-blue-400" />
    </div>
  )
}
