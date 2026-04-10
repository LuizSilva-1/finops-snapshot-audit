import { useEffect, useState } from 'react'
import { awsAccounts, collection } from '../services/api'

export default function HistoryPage() {
  const [accounts, setAccounts] = useState([])
  const [accountId, setAccountId] = useState('')
  const [service, setService] = useState('ec2')
  const [rows, setRows] = useState([])

  useEffect(() => { awsAccounts.list().then((r) => setAccounts(r.data)) }, [])

  const load = async () => {
    const res = await collection.history(Number(accountId), service)
    setRows(res.data)
  }

  return (
    <div>
      <h2>Histórico e Comparação de Execuções</h2>
      <select value={accountId} onChange={(e) => setAccountId(e.target.value)}>
        <option value=''>Conta</option>
        {accounts.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
      </select>
      <select value={service} onChange={(e) => setService(e.target.value)} style={{ marginLeft: 8 }}>
        <option value='ec2'>EC2</option>
        <option value='rds'>RDS</option>
      </select>
      <button onClick={load} disabled={!accountId} style={{ marginLeft: 8 }}>Carregar</button>

      <table width='100%' border='1' cellPadding='6' style={{ marginTop: 10 }}>
        <thead><tr><th>Run</th><th>Status</th><th>Início</th><th>Fim</th><th>Total</th><th>Novos</th><th>Removidos</th><th>Alterados</th></tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <td>{r.id}</td><td>{r.status}</td><td>{new Date(r.started_at).toLocaleString()}</td><td>{r.finished_at ? new Date(r.finished_at).toLocaleString() : '-'}</td>
              <td>{r.total_resources}</td><td>{r.new_count}</td><td>{r.removed_count}</td><td>{r.changed_count}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
