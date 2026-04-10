import { useEffect, useState } from 'react'
import { awsAccounts } from '../services/api'
import { apiErrorMessage } from '../services/errors'

export default function AwsAccountsPage() {
  const [rows, setRows] = useState([])
  const [form, setForm] = useState({ name: '', account_id: '', role_arn: '', external_id: '', default_region: 'us-east-1' })
  const [credForm, setCredForm] = useState({ access_key_id: '', secret_access_key: '', session_token: '' })
  const [credStatus, setCredStatus] = useState({ configured: false, updated_at: null })
  const [msg, setMsg] = useState('')

  const load = () => awsAccounts.list().then((r) => setRows(r.data))
  const loadCredStatus = () => awsAccounts.credentialsStatus().then((r) => setCredStatus(r.data))
  useEffect(() => { load(); loadCredStatus() }, [])

  const create = async (e) => {
    e.preventDefault()
    setMsg('')
    try {
      await awsAccounts.create(form)
      setForm({ name: '', account_id: '', role_arn: '', external_id: '', default_region: 'us-east-1' })
      setMsg('Conta criada com status pendente')
      load()
    } catch (err) {
      setMsg(apiErrorMessage(err, 'Falha'))
    }
  }

  const saveCreds = async (e) => {
    e.preventDefault()
    setMsg('')
    try {
      await awsAccounts.saveCredentials(credForm)
      setCredForm({ access_key_id: '', secret_access_key: '', session_token: '' })
      setMsg('Credenciais base salvas no backend (criptografadas)')
      loadCredStatus()
    } catch (err) {
      setMsg(apiErrorMessage(err, 'Falha ao salvar credenciais base'))
    }
  }

  const testAccount = async (id) => {
    setMsg('')
    try {
      const res = await awsAccounts.test(id)
      setMsg(res.data?.ok ? 'Teste de role concluído com sucesso' : `Falha no teste: ${res.data?.error || 'erro'}`)
      load()
    } catch (err) {
      setMsg(apiErrorMessage(err, 'Falha ao testar conta'))
    }
  }

  const humanStatus = (status) => {
    if (!status) return '-'
    if (status === 'pending') return 'pendente'
    if (status === 'ok') return 'ok'
    if (status === 'error: sem-cred-base') return 'erro: sem credenciais AWS base no backend'
    if (status.startsWith('error: ')) return `erro: ${status.slice(7)}`
    return status
  }

  return (
    <div>
      <h2>Contas AWS (AssumeRole)</h2>
      <h3>Credenciais AWS Base (para AssumeRole)</h3>
      <form onSubmit={saveCreds} style={{ display: 'grid', gridTemplateColumns: 'repeat(2,1fr)', gap: 8, marginBottom: 12 }}>
        <input placeholder='AWS Access Key ID' value={credForm.access_key_id} onChange={(e) => setCredForm({ ...credForm, access_key_id: e.target.value })} />
        <input type='password' placeholder='AWS Secret Access Key' value={credForm.secret_access_key} onChange={(e) => setCredForm({ ...credForm, secret_access_key: e.target.value })} />
        <input type='password' placeholder='AWS Session Token (opcional)' value={credForm.session_token} onChange={(e) => setCredForm({ ...credForm, session_token: e.target.value })} />
        <button>Salvar Credenciais Base</button>
      </form>
      <p>
        Credenciais base: {credStatus.configured ? 'configuradas' : 'não configuradas'}
        {credStatus.updated_at ? ` (atualizado em ${new Date(credStatus.updated_at).toLocaleString()})` : ''}
      </p>

      <h3>Cadastrar Conta/Role</h3>
      <form onSubmit={create} style={{ display: 'grid', gridTemplateColumns: 'repeat(2,1fr)', gap: 8, marginBottom: 16 }}>
        <input placeholder='Nome amigável' value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
        <input placeholder='Account ID' value={form.account_id} onChange={(e) => setForm({ ...form, account_id: e.target.value })} />
        <input placeholder='Role ARN' value={form.role_arn} onChange={(e) => setForm({ ...form, role_arn: e.target.value })} />
        <input placeholder='External ID (opcional)' value={form.external_id} onChange={(e) => setForm({ ...form, external_id: e.target.value })} />
        <input placeholder='Região padrão' value={form.default_region} onChange={(e) => setForm({ ...form, default_region: e.target.value })} />
        <button>Cadastrar Conta</button>
      </form>
      {msg && <p>{msg}</p>}
      <table width='100%' border='1' cellPadding='6'>
        <thead><tr><th>Nome</th><th>Account</th><th>Status</th><th>Última Coleta</th><th>Ações</th></tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <td>{r.name}</td>
              <td>{r.account_id}</td>
              <td>{humanStatus(r.integration_status)}</td>
              <td>{r.last_collection_at ? new Date(r.last_collection_at).toLocaleString() : '-'}</td>
              <td><button onClick={() => testAccount(r.id)}>Testar</button></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
