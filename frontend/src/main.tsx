import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import './index.css'

type Result = { sql: string; columns: string[]; rows: (string | number | null)[][]; chart: 'bar' | 'line' | null
  insight: string; recovered: boolean; truncated: boolean }
type Item = { question: string; sql: string; ok: number; rows: number }

const examples = ['Which products are below their reorder level?', 'Orders per month in 2026',
  'Average delivery days per carrier', 'Top 5 suppliers by units ordered']

function App() {
  const [question, setQuestion] = useState('')
  const [result, setResult] = useState<Result | null>(null)
  const [history, setHistory] = useState<Item[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const loadHistory = () => fetch('/api/history').then(r => r.json()).then(setHistory).catch(() => {})
  useEffect(() => { loadHistory() }, [])

  async function ask(q: string) {
    setBusy(true); setError(''); setResult(null)
    try {
      const res = await fetch('/api/query', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q }) })
      const body = await res.json().catch(() => null)
      if (!res.ok) throw new Error(typeof body?.detail === 'string' ? body.detail : `Request failed (${res.status})`)
      setResult(body)
    } catch (e) { setError((e as Error).message) } finally { setBusy(false); loadHistory() }
  }

  const data = result?.chart ? result.rows.map(r => ({ label: String(r[0]), value: Number(r[1]) })) : []
  return (
    <div className="mx-auto grid min-h-screen max-w-6xl gap-6 p-4 lg:grid-cols-[1fr_17rem]">
      <main className="min-w-0 space-y-4">
        <h1 className="text-xl font-semibold">Supply chain analytics</h1>
        <form className="flex gap-2" onSubmit={e => { e.preventDefault(); ask(question) }}>
          <input className="min-w-0 flex-1 rounded border px-3 py-2" aria-label="Question" value={question} maxLength={500}
            placeholder="Ask about orders, shipments, inventory or suppliers" onChange={e => setQuestion(e.target.value)} />
          <button disabled={busy || question.trim().length < 3} className="rounded bg-indigo-700 px-4 py-2 text-white disabled:opacity-40">
            {busy ? 'Running' : 'Run'}</button>
        </form>
        <div className="flex flex-wrap gap-2">
          {examples.map(x => <button key={x} className="rounded border px-2 py-1 text-sm" onClick={() => { setQuestion(x); ask(x) }}>{x}</button>)}
        </div>
        {error && <p role="alert" className="text-red-600">{error}</p>}
        {result && <>
          {result.insight && <p className="rounded bg-indigo-100 p-3 text-black">{result.insight}</p>}
          {result.recovered && <p className="text-sm text-amber-700">The first query failed, so a corrected one was used.</p>}
          {result.chart && <div className="h-64"><ResponsiveContainer>
            {result.chart === 'bar'
              ? <BarChart data={data}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="label" /><YAxis /><Tooltip /><Bar dataKey="value" fill="#4338ca" /></BarChart>
              : <LineChart data={data}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="label" /><YAxis /><Tooltip /><Line dataKey="value" stroke="#4338ca" /></LineChart>}
          </ResponsiveContainer></div>}
          <div className="overflow-x-auto"><table className="w-full text-left text-sm">
            <thead><tr>{result.columns.map(c => <th key={c} className="border-b p-2">{c}</th>)}</tr></thead>
            <tbody>{result.rows.map((r, i) => <tr key={i}>{r.map((v, j) => <td key={j} className="border-b p-2">{v ?? '-'}</td>)}</tr>)}</tbody>
          </table></div>
          {result.rows.length === 0 && <p>No rows matched.</p>}
          {result.truncated && <p className="text-sm">Showing the first rows only.</p>}
          <details><summary>SQL used</summary><pre className="overflow-x-auto p-2 text-sm">{result.sql}</pre></details>
        </>}
      </main>
      <aside className="space-y-2">
        <h2 className="font-semibold">History</h2>
        {history.length === 0 && <p className="text-sm">Your questions appear here.</p>}
        {history.map((h, i) => <button key={i} className="block w-full text-left text-sm underline" title={h.sql}
          onClick={() => setQuestion(h.question)}>{h.ok ? '' : '(failed) '}{h.question}</button>)}
      </aside>
    </div>
  )
}

createRoot(document.getElementById('root')!).render(<App />)
