import { Link, useLocation, useNavigate } from 'react-router-dom'
import { auth } from '../services/api'

export default function Layout({ children }) {
  const location = useLocation()
  const navigate = useNavigate()

  const links = [
    ['/', 'Dashboard'],
    ['/aws-accounts', 'Contas AWS'],
    ['/collection', 'Coleta'],
    ['/ec2', 'EC2 FinOps'],
    ['/rds', 'RDS FinOps'],
    ['/iam-audit', 'IAM Audit'],
    ['/history', 'Histórico'],
    ['/findings', 'Achados FinOps'],
  ]

  return (
    <div style={{ display: 'flex', minHeight: '100vh', fontFamily: 'Arial, sans-serif' }}>
      <aside style={{ width: 230, borderRight: '1px solid #ddd', padding: 16 }}>
        <h3>FinOps Investigator</h3>
        {links.map(([to, label]) => (
          <div key={to} style={{ marginBottom: 10 }}>
            <Link to={to} style={{ color: location.pathname === to ? '#0b57d0' : '#444' }}>{label}</Link>
          </div>
        ))}
        <button onClick={() => { auth.clear(); navigate('/login') }}>Sair</button>
      </aside>
      <main style={{ flex: 1, padding: 20 }}>{children}</main>
    </div>
  )
}
