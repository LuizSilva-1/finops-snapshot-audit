import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { auth } from '../services/api'
import { apiErrorMessage } from '../services/errors'

export default function LoginPage() {
  const [email, setEmail] = useState('admin@example.com')
  const [password, setPassword] = useState('finops123')
  const [mode, setMode] = useState('register')
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    try {
      if (mode === 'register') {
        await auth.register({ email, password })
      }
      const res = await auth.login({ email, password })
      auth.setToken(res.data.access_token)
      navigate('/')
    } catch (err) {
      setError(apiErrorMessage(err, 'Falha na autenticação'))
    }
  }

  return (
    <div style={{ maxWidth: 380, margin: '80px auto', fontFamily: 'Arial, sans-serif' }}>
      <h2>FinOps Investigator</h2>
      <p>{mode === 'login' ? 'Entrar' : 'Criar usuário'}</p>
      <form onSubmit={submit}>
        <input value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" style={{ width: '100%', marginBottom: 8 }} />
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Senha" style={{ width: '100%', marginBottom: 8 }} />
        <button type="submit">{mode === 'login' ? 'Entrar' : 'Registrar + Entrar'}</button>
      </form>
      <button onClick={() => setMode(mode === 'login' ? 'register' : 'login')} style={{ marginTop: 8 }}>
        {mode === 'login' ? 'Primeiro acesso? Registrar' : 'Já tenho conta'}
      </button>
      {error && <p style={{ color: 'red' }}>{error}</p>}
    </div>
  )
}
