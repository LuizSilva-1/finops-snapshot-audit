import { useEffect, useState } from 'react'
import { dashboard } from '../services/api'

export default function DashboardPage() {
  const [data, setData] = useState(null)

  useEffect(() => {
    dashboard.summary().then((res) => setData(res.data)).catch(() => setData(null))
  }, [])

  const card = (label, value, help) => (
    <div style={{ border: '1px solid #ddd', padding: 12, borderRadius: 8 }}>
      <div style={{ fontSize: 12, color: '#555' }}>{label}</div>
      <div style={{ fontSize: 24, fontWeight: 700 }}>{value ?? '-'}</div>
      <div style={{ fontSize: 12, color: '#666', marginTop: 6 }}>{help}</div>
    </div>
  )

  return (
    <div>
      <h2>Dashboard Investigativo</h2>
      <p style={{ fontSize: 13, color: '#555', marginBottom: 10 }}>
        Painel de resumo da última fase investigativa. As métricas consolidam resultados das coletas já salvas no banco local.
      </p>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, minmax(0,1fr))', gap: 10 }}>
        {card('Contas AWS cadastradas', data?.total_accounts, 'Quantidade de contas integradas no sistema.')}
        {card('Recursos monitorados', data?.total_resources, 'Total de recursos encontrados no último snapshot por serviço.')}
        {card('Mudanças detectadas', data?.changes_detected, 'Soma de recursos que tiveram alteração entre execuções.')}
        {card('Novos recursos detectados', data?.new_resources_detected, 'Recursos que não existiam na execução anterior.')}
        {card('Recursos removidos', data?.removed_resources_detected, 'Recursos que existiam antes e não aparecem mais.')}
        {card('Recursos possivelmente ociosos', data?.potentially_idle_resources, 'Atualmente considera EC2 em estado stopped.')}
        {card('Alertas de desperdício', data?.waste_alerts, 'Achados abertos de potencial desperdício (tags, ociosidade, crescimento).')}
        {card('Data/hora da última coleta', data?.last_collection_at ? new Date(data.last_collection_at).toLocaleString() : '-', 'Referência temporal mais recente de coleta consolidada.')}
      </div>

      <div style={{ marginTop: 14, border: '1px solid #ddd', borderRadius: 8, padding: 12 }}>
        <strong>Como interpretar rapidamente:</strong>
        <ul style={{ margin: '8px 0 0 18px' }}>
          <li><strong>Novos recursos</strong>: criação/cadastro recente em relação ao snapshot anterior.</li>
          <li><strong>Mudanças detectadas</strong>: houve alteração de configuração relevante no recurso.</li>
          <li><strong>Alertas de desperdício</strong>: indícios investigativos, não confirmação automática de problema.</li>
        </ul>
      </div>
    </div>
  )
}
