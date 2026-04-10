import { useEffect, useState } from 'react'
import { awsAccounts, collection } from '../services/api'

export default function ResourcesPage({ service }) {
  const [accounts, setAccounts] = useState([])
  const [accountId, setAccountId] = useState('')
  const [data, setData] = useState(null)
  const storageKey = `finops_resources_${service}`

  useEffect(() => { awsAccounts.list().then((r) => setAccounts(r.data)) }, [])
  useEffect(() => {
    const raw = sessionStorage.getItem(storageKey)
    if (!raw) return
    try {
      const parsed = JSON.parse(raw)
      if (parsed?.accountId) setAccountId(String(parsed.accountId))
      if (parsed?.data) setData(parsed.data)
    } catch (_) {
      sessionStorage.removeItem(storageKey)
    }
  }, [storageKey])

  const load = async () => {
    const res = await collection.latestResources(Number(accountId), service)
    setData(res.data)
    sessionStorage.setItem(storageKey, JSON.stringify({ accountId, data: res.data }))
  }

  const onChangeAccount = (value) => {
    setAccountId(value)
    setData(null)
    sessionStorage.removeItem(storageKey)
  }

  return (
    <div>
      <h2>{service.toUpperCase()} FinOps</h2>
      <p style={{ fontSize: 12, color: '#555' }}>
        Campo de auditoria: o valor exibido é o ator encontrado no CloudTrail (best effort) para o recurso e pode representar a
        última ação relevante disponível, não necessariamente o criador original.
      </p>
      <select value={accountId} onChange={(e) => onChangeAccount(e.target.value)}>
        <option value=''>Selecione a conta</option>
        {accounts.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
      </select>
      <button onClick={load} disabled={!accountId} style={{ marginLeft: 8 }}>Carregar</button>

      {data?.run && (
        <p>
          Run #{data.run.id} | Total {data.run.total_resources} | Novos {data.run.new_count} | Removidos {data.run.removed_count} | Alterados {data.run.changed_count}
        </p>
      )}

      <table width='100%' border='1' cellPadding='6'>
        <thead>
          <tr><th>ID</th><th>Nome</th><th>Região</th><th>Tipo/Classe</th><th>Status</th><th>Owner</th><th>CostCenter</th><th>Ator CloudTrail</th><th>Data Evento</th></tr>
        </thead>
        <tbody>
          {(data?.resources || []).map((r) => (
            <tr key={r.id} style={{ background: r.state === 'stopped' ? '#fff4dd' : 'transparent' }}>
              <td>{r.resource_id}</td>
              <td>{r.resource_name || '-'}</td>
              <td>{r.region}</td>
              <td>{r.resource_type || '-'}</td>
              <td>{r.state || '-'}</td>
              <td>{r.owner_tag || '-'}</td>
              <td>{r.cost_center_tag || '-'}</td>
              <td>{r.creator_arn || '-'}</td>
              <td>{r.creator_event_time ? new Date(r.creator_event_time).toLocaleString() : '-'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
