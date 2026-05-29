interface Props { signal: string }

const CLASS: Record<string, string> = {
  STRONG_BUY:  'bg-green-700 text-green-100',
  BUY:         'bg-green-900 text-green-300',
  NEUTRAL:     'bg-gray-800 text-gray-400',
  SELL:        'bg-red-900 text-red-300',
  STRONG_SELL: 'bg-red-700 text-red-100',
}

export default function SignalBadge({ signal }: Props) {
  const cls = CLASS[signal] ?? CLASS.NEUTRAL
  return (
    <span className={`text-xs font-bold px-2 py-0.5 rounded ${cls}`}>
      {signal.replace('_', ' ')}
    </span>
  )
}
