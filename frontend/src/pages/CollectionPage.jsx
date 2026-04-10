import { useEffect, useState } from 'react'
import { awsAccounts, collection } from '../services/api'
import { apiErrorMessage } from '../services/errors'

export default function CollectionPage() {
  const [accounts, setAccounts] = useState([])
  const [awsAccountId, setAwsAccountId] = useState('')
  const [regions, setRegions] = useState('us-east-1')
  const [services, setServices] = useState(['ec2', 'rds'])
  const [result, setResult] = useState(null)
  const [running, setRunning] = useState(false)
  const [msg, setMsg] = useState('')

  useEffect(() => { awsAccounts.list().then((r) => setAccounts(r.data)) }, [])

  const toggle = (svc) => setServices((prev) => prev.includes(svc) ? prev.filter((s) => s !== svc) : [...prev, svc])

  const run = async () => {
    if (running) return
    setRunning(true)
    setMsg('Coleta em andamento...')
    setResult(null)
    try {
      const res = await collection.run({
        aws_account_id: Number(awsAccountId),
        services,
        regions: regions.split(',').map((v) => v.trim()).filter(Boolean),
        include_audit: true,
      })
      setResult(res.data)
      setMsg('Coleta concluída com sucesso')
    } catch (err) {
      setMsg(apiErrorMessage(err, 'Falha na coleta'))
    } finally {
      setRunning(false)
    }
  }

  return (
    <div>
      <h2>Executar Coleta Manual</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 8 }}>
        <select value={awsAccountId} onChange={(e) => setAwsAccountId(e.target.value)}>
          <option value=''>Selecione a conta AWS</option>
          {accounts.map((a) => <option key={a.id} value={a.id}>{a.name} ({a.account_id})</option>)}
        </select>
        <input value={regions} onChange={(e) => setRegions(e.target.value)} placeholder='Regiões CSV' />
        <div>
          <label><input type='checkbox' checked={services.includes('ec2')} onChange={() => toggle('ec2')} />EC2</label>
          <label style={{ marginLeft: 8 }}><input type='checkbox' checked={services.includes('rds')} onChange={() => toggle('rds')} />RDS</label>
        </div>
      </div>
      <button onClick={run} disabled={!awsAccountId || running} style={{ marginTop: 10 }}>
        {running ? 'Coletando...' : 'Rodar Coleta'}
      </button>
      {msg && <p style={{ marginTop: 8 }}>{msg}</p>}

      {result && (
        <pre style={{ marginTop: 16, background: '#f6f6f6', padding: 10 }}>{JSON.stringify(result, null, 2)}</pre>
      )}
    </div>
  )
}
