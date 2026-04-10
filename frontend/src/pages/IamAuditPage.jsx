import { useEffect, useMemo, useState } from 'react'
import { awsAccounts, iamAudit } from '../services/api'
import { apiErrorMessage } from '../services/errors'

function Card({ label, value }) {
  return (
    <div style={{ border: '1px solid #ddd', borderRadius: 8, padding: 12 }}>
      <div style={{ fontSize: 12, color: '#555' }}>{label}</div>
      <div style={{ fontSize: 24, fontWeight: 700 }}>{value ?? '-'}</div>
    </div>
  )
}

export default function IamAuditPage() {
  const [accounts, setAccounts] = useState([])
  const [accountId, setAccountId] = useState('')
  const [params, setParams] = useState({ access_key_old_days: 90, access_key_unused_days: 45, user_inactive_days: 90 })
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    awsAccounts.list().then((r) => setAccounts(r.data)).catch(() => setAccounts([]))
  }, [])

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const res = await iamAudit.get(Number(accountId), params)
      setData(res.data)
    } catch (err) {
      setError(apiErrorMessage(err, 'Falha ao carregar auditoria IAM'))
      setData(null)
    } finally {
      setLoading(false)
    }
  }

  const usersRows = useMemo(() => data?.users || [], [data])

  return (
    <div>
      <h2>Painel de Auditoria IAM</h2>

      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr 1fr 1fr auto', gap: 8, marginBottom: 12 }}>
        <select value={accountId} onChange={(e) => setAccountId(e.target.value)}>
          <option value=''>Selecione a conta AWS</option>
          {accounts.map((a) => <option key={a.id} value={a.id}>{a.name} ({a.account_id})</option>)}
        </select>
        <input
          type='number'
          min='1'
          value={params.access_key_old_days}
          onChange={(e) => setParams({ ...params, access_key_old_days: Number(e.target.value) })}
          placeholder='Key velha (dias)'
        />
        <input
          type='number'
          min='1'
          value={params.access_key_unused_days}
          onChange={(e) => setParams({ ...params, access_key_unused_days: Number(e.target.value) })}
          placeholder='Key sem uso (dias)'
        />
        <input
          type='number'
          min='1'
          value={params.user_inactive_days}
          onChange={(e) => setParams({ ...params, user_inactive_days: Number(e.target.value) })}
          placeholder='Usuario inativo (dias)'
        />
        <button onClick={load} disabled={!accountId || loading}>{loading ? 'Carregando...' : 'Auditar'}</button>
      </div>

      {error && <p style={{ color: '#b00020' }}>{error}</p>}

      {data && (
        <>
          <p style={{ marginBottom: 10 }}>
            Conta: <strong>{data.account?.name}</strong> ({data.account?.account_id}) | Gerado em: {new Date(data.generated_at).toLocaleString()}
          </p>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, minmax(0,1fr))', gap: 10, marginBottom: 14 }}>
            <Card label='IAM Users' value={data.summary?.users_total} />
            <Card label='Sem MFA' value={data.summary?.users_without_mfa} />
            <Card label='Users com Access Key' value={data.summary?.users_with_access_keys} />
            <Card label='Keys nunca usadas' value={data.summary?.keys_never_used} />
            <Card label='Risk Score' value={data.summary?.risk_score} />
            <Card label='Keys totais' value={data.summary?.access_keys_total} />
            <Card label='Keys ativas' value={data.summary?.active_access_keys} />
            <Card label='Keys inativas' value={data.summary?.inactive_access_keys} />
            <Card label='Keys sem uso recente' value={data.summary?.keys_unused_long_time} />
            <Card label='Users sem login recente' value={data.summary?.users_without_recent_console_login} />
          </div>

          <h3>Achados de Auditoria</h3>
          <table width='100%' border='1' cellPadding='6' style={{ marginBottom: 14 }}>
            <thead>
              <tr><th>Severidade</th><th>Tipo</th><th>Usuário</th><th>Access Key</th><th>Título</th><th>Mensagem</th></tr>
            </thead>
            <tbody>
              {(data.findings || []).map((f, idx) => (
                <tr key={`${f.type}-${f.user_name}-${idx}`} style={{ background: f.severity === 'high' ? '#ffe8e8' : f.severity === 'medium' ? '#fff7e2' : 'transparent' }}>
                  <td>{f.severity}</td>
                  <td>{f.type}</td>
                  <td>{f.user_name || '-'}</td>
                  <td>{f.access_key_id || '-'}</td>
                  <td>{f.title}</td>
                  <td>{f.message}</td>
                </tr>
              ))}
            </tbody>
          </table>

          <h3>Usuários IAM</h3>
          <table width='100%' border='1' cellPadding='6'>
            <thead>
              <tr>
                <th>User</th><th>MFA</th><th>Console</th><th>Último login</th><th>Dias sem login</th><th>Policies</th><th>Admin</th><th>Qtd Keys</th><th>Resumo Keys</th>
              </tr>
            </thead>
            <tbody>
              {usersRows.map((u) => (
                <tr key={u.user_name} style={{ background: !u.mfa_enabled ? '#ffe8e8' : 'transparent' }}>
                  <td>{u.user_name}</td>
                  <td>{u.mfa_enabled ? 'Sim' : 'Não'}</td>
                  <td>{u.console_password_enabled ? 'Sim' : 'Não'}</td>
                  <td>{u.password_last_used ? new Date(u.password_last_used).toLocaleString() : '-'}</td>
                  <td>{u.password_last_used_days ?? '-'}</td>
                  <td>{u.has_policies ? 'Sim' : 'Não'}</td>
                  <td>{u.has_admin_privileges ? 'Sim' : 'Não'}</td>
                  <td>{u.access_keys_count}</td>
                  <td>
                    {(u.access_keys || []).map((k) => (
                      <div key={k.access_key_id}>
                        {k.access_key_id} | {k.status} | age={k.key_age_days ?? '-'}d | last={k.last_used_days ?? 'never'}d
                      </div>
                    ))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {data.warnings?.length > 0 && (
            <>
              <h3>Warnings</h3>
              <ul>
                {data.warnings.map((w, idx) => <li key={idx}>{w}</li>)}
              </ul>
            </>
          )}
        </>
      )}
    </div>
  )
}
