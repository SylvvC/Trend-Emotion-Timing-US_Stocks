import axios from 'axios'

const BASE = '/api'

export const api = {
  health: () => axios.get(`${BASE}/health`),

  scan: (universe?: string, refresh = false) =>
    axios.get(`${BASE}/scan`, { params: { universe, refresh } }),

  stock: (symbol: string, includHistory = true) =>
    axios.get(`${BASE}/stock/${symbol}`, { params: { include_history: includHistory } }),

  stockChartUrl: (symbol: string) => `${BASE}/stock/${symbol}/chart`,

  tetChartUrl: (universe?: string, refresh = false) =>
    `${BASE}/tet-chart?${new URLSearchParams({ ...(universe ? { universe } : {}), refresh: String(refresh) })}`,

  portfolio: (universe?: string, minTrend?: number) =>
    axios.get(`${BASE}/portfolio`, { params: { universe, min_trend: minTrend } }),

  portfolioChartUrl: () => `${BASE}/portfolio/chart`,

  strongSignals: (universe?: string) =>
    axios.get(`${BASE}/signals/strong`, { params: { universe } }),

  marketSummary: () => axios.get(`${BASE}/market/summary`),

  universeConfig: () => axios.get(`${BASE}/config/universe`),
}
