import { BrowserRouter, Navigate, Outlet, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import { auth } from './services/api'
import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import AwsAccountsPage from './pages/AwsAccountsPage'
import CollectionPage from './pages/CollectionPage'
import ResourcesPage from './pages/ResourcesPage'
import HistoryPage from './pages/HistoryPage'
import FindingsPage from './pages/FindingsPage'
import IamAuditPage from './pages/IamAuditPage'

function ProtectedLayout() {
  if (!auth.getToken()) {
    return <Navigate to='/login' replace />
  }
  return <Layout><Outlet /></Layout>
}

export default function App() {
  return (
    <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <Routes>
        <Route path='/login' element={<LoginPage />} />
        <Route element={<ProtectedLayout />}>
          <Route path='/' element={<DashboardPage />} />
          <Route path='/aws-accounts' element={<AwsAccountsPage />} />
          <Route path='/collection' element={<CollectionPage />} />
          <Route path='/ec2' element={<ResourcesPage key='ec2' service='ec2' />} />
          <Route path='/rds' element={<ResourcesPage key='rds' service='rds' />} />
          <Route path='/history' element={<HistoryPage />} />
          <Route path='/findings' element={<FindingsPage />} />
          <Route path='/iam-audit' element={<IamAuditPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
