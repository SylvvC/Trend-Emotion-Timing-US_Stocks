import { useState, useCallback } from 'react'
import { api } from '../api/client'

export interface StockRow {
  symbol: string
  timestamp: string
  trend_score: number | null
  ratio_trend_score: number | null
  joint_trend_score: number | null
  emotion_index: number | null
  anchored_trend_score: number | null
  timing_indicator: number | null
  historical_volatility: number | null
  estimated_return: number | null
  signal: string
}

export interface MarketSummary {
  universe_size: number
  analyzed: number
  strong_buy: number
  buy: number
  neutral: number
  sell: number
  strong_sell: number
  avg_timing: number
  avg_emotion: number
  avg_anchored_trend: number
  uptrend_pct: number
  scan_time: string
  benchmark: string
}

export function useScan() {
  const [loading, setLoading] = useState(false)
  const [stocks, setStocks] = useState<StockRow[]>([])
  const [summary, setSummary] = useState<MarketSummary | null>(null)
  const [error, setError] = useState<string | null>(null)

  const scan = useCallback(async (universe?: string, refresh = false) => {
    setLoading(true)
    setError(null)
    try {
      const res = await api.scan(universe, refresh)
      setStocks(res.data.stocks || [])
      setSummary(res.data.summary || null)
    } catch (e: any) {
      setError(e?.response?.data?.detail || e?.message || 'Scan failed')
    } finally {
      setLoading(false)
    }
  }, [])

  return { loading, stocks, summary, error, scan }
}
