import { useEffect, useState } from 'react'
import { findings } from '../services/api'

export default function FindingsPage() {
  const [rows, setRows] = useState([])
  const [service, setService] = useState('')

  const load = () => findings.list({ status: 'open', service: service || undefined }).then((r) => setRows(r.data))
  useEffect(() => { load() }, [service])

  return (
    <div>
      <h2>Achados FinOps</h2>
      <select value={service} onChange={(e) => setService(e.target.value)}>
        <option value=''>Todos serviços</option>
        <option value='ec2'>EC2</option>
        <option value='rds'>RDS</option>
      </select>
      <table width='100%' border='1' cellPadding='6' style={{ marginTop: 10 }}>
        <thead><tr><th>Tipo</th><th>Severidade</th><th>Título</th><th>Descrição</th><th>Serviço</th><th>Recurso</th><th>Região</th><th>Data</th></tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <td>{r.finding_type}</td>
              <td>{r.severity}</td>
              <td>{r.title}</td>
              <td>{r.description}</td>
              <td>{r.service}</td>
              <td>{r.resource_name || r.resource_id || '-'}</td>
              <td>{r.region || '-'}</td>
              <td>{new Date(r.created_at).toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
