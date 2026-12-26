import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import './index.css'

type Totals = { units: number; revenue: number; profit: number }
type Result = { price_pct: number; baseline: Totals; scenario: Totals; median: number; low: number; high: number; if_more_sensitive: number; warnings: string[] }
type Message = { question: string; answer?: string; results?: Result[] }
type Overview = Totals & { products: number; low_stock: number }

const inr = (n: number) => '₹' + Math.round(n).toLocaleString('en-IN')
const signed = (n: number) => (n >= 0 ? '+' : '−') + inr(Math.abs(n))
const examples = ['What if I raise prices by 10%?', 'Compare price increases of 5%, 10% and 15%', 'Raise prices 5% and cut marketing 15%']

function Results({ results }: { results: Result[] }) {
  const data = results.map(r => ({ name: `${r.price_pct > 0 ? '+' : ''}${r.price_pct}%`, 'Median gain': Math.round(r.median), 'If 25% more price-sensitive': Math.round(r.if_more_sensitive) }))
  const warnings = [...new Set(results.flatMap(r => r.warnings))]
  return (
    <div className="space-y-3">
      <div className="card h-64">
        <ResponsiveContainer>
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
            <XAxis dataKey="name" /><YAxis width={70} tickFormatter={v => `${v / 1000}k`} />
            <Tooltip formatter={v => signed(Number(v))} contentStyle={{ color: '#0f172a' }} /><Legend />
            <Bar dataKey="Median gain" fill="#6366f1" /><Bar dataKey="If 25% more price-sensitive" fill="#f59e0b" />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <div className="card overflow-x-auto">
        <table className="w-full text-right text-sm whitespace-nowrap">
          <thead className="text-slate-500"><tr>{['Price', 'Revenue', 'Profit', 'Profit change (90% range)'].map(h => <th key={h} className="px-2 py-1">{h}</th>)}</tr></thead>
          <tbody>
            <tr><td className="px-2">Now</td><td className="px-2">{inr(results[0].baseline.revenue)}</td><td className="px-2">{inr(results[0].baseline.profit)}</td><td /></tr>
            {results.map((r, i) => <tr key={i}><td className="px-2 py-1">{data[i].name}</td><td className="px-2">{inr(r.scenario.revenue)}</td><td className="px-2">{inr(r.scenario.profit)}</td><td className="px-2">{signed(r.low)} to {signed(r.high)}</td></tr>)}
          </tbody>
        </table>
      </div>
      {warnings.map(w => <p key={w} className="text-xs text-amber-600 dark:text-amber-400">⚠ {w}</p>)}
    </div>
  )
}

function App() {
  const [dark, setDark] = useState(true)
  const [messages, setMessages] = useState<Message[]>([])
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [overview, setOverview] = useState<Overview>()
  const [offline, setOffline] = useState(false)

  useEffect(() => { document.documentElement.classList.toggle('dark', dark) }, [dark])
  useEffect(() => {
    fetch('/api/overview').then(r => { if (!r.ok) throw new Error(); return r.json() }).then(setOverview).catch(() => setOffline(true))
  }, [])

  async function ask(question: string) {
    if (!question.trim() || busy) return
    setBusy(true); setText('')
    setMessages(m => [...m, { question }])
    let reply: Partial<Message>
    try {
      const r = await fetch('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: question }) })
      if (!r.ok) throw new Error()
      reply = await r.json()
    } catch { reply = { answer: 'Request failed. Is the backend running? Check its window for details.' } }
    setMessages(m => m.map((x, i) => i === m.length - 1 ? { ...x, ...reply } : x))
    setBusy(false)
  }

  const kpis = overview && [['Revenue', inr(overview.revenue)], ['Profit', inr(overview.profit)], ['Units', Math.round(overview.units).toLocaleString('en-IN')], ['Low stock (< 14 days)', `${overview.low_stock} of ${overview.products}`]]

  return (
    <div className="flex h-screen">
      <aside className="hidden w-60 flex-col gap-3 border-r border-slate-200 p-4 md:flex dark:border-slate-800">
        <h1 className="text-xl font-bold text-indigo-500">◈ TwinMind AI</h1>
        <button className="rounded-lg bg-indigo-600 py-2 text-white disabled:opacity-50" disabled={busy} onClick={() => setMessages([])}>+ New conversation</button>
        <div className="flex-1 space-y-2 overflow-y-auto text-sm text-slate-500">{messages.map((m, i) => <p key={i} className="truncate">{m.question}</p>)}</div>
        <button className="text-sm" onClick={() => setDark(!dark)}>{dark ? '☀ Light' : '☾ Dark'} theme</button>
      </aside>
      <main className="flex min-w-0 flex-1 flex-col">
        <div className="flex-1 space-y-5 overflow-y-auto p-6">
          {!messages.length && (
            <div className="mx-auto mt-16 max-w-xl space-y-4 text-center">
              <h2 className="text-3xl font-bold">Test a decision before you make it</h2>
              <p className="text-slate-500">Ask a price or marketing question. Synthetic data.</p>
              {examples.map(e => <button key={e} className="card block w-full hover:border-indigo-500" onClick={() => ask(e)}>{e}</button>)}
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className="mx-auto max-w-3xl space-y-3">
              <p className="ml-auto w-fit rounded-2xl bg-indigo-600 px-4 py-2 text-white">{m.question}</p>
              {m.answer ? <p className="card whitespace-pre-wrap">{m.answer}</p> : <p className="animate-pulse text-slate-500">Simulating… the first run can take a minute.</p>}
              {!!m.results?.length && <Results results={m.results} />}
            </div>
          ))}
        </div>
        <div className="mx-auto flex w-full max-w-3xl gap-2 p-4">
          <input className="card flex-1 !py-3" aria-label="Question" maxLength={500} placeholder="What if I raise prices by 10%?" value={text} onChange={e => setText(e.target.value)} onKeyDown={e => e.key === 'Enter' && ask(text)} />
          <button className="rounded-2xl bg-indigo-600 px-5 text-white disabled:opacity-50" disabled={busy} onClick={() => ask(text)}>Ask</button>
        </div>
      </main>
      <aside className="hidden w-64 space-y-3 overflow-y-auto border-l border-slate-200 p-4 lg:block dark:border-slate-800">
        <h3 className="font-semibold">Next 30 days (projected)</h3>
        {offline && <p className="text-sm text-amber-500">Backend not reachable.</p>}
        {kpis?.map(([k, v]) => <div key={k} className="card"><p className="text-xs text-slate-500">{k}</p><p className="text-lg font-semibold">{v}</p></div>)}
      </aside>
    </div>
  )
}

createRoot(document.getElementById('root')!).render(<App />)
