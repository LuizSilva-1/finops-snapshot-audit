# FinOps Investigator

Portal investigativo FinOps para AWS focado em:
- comparação entre execuções
- detecção de recursos novos/removidos/alterados
- sinais de desperdício (stopped, sem tags, crescimento anormal)
- rastreabilidade inicial de criador via CloudTrail (best effort)

## Stack escolhida
- Backend: FastAPI + SQLAlchemy + PostgreSQL + boto3
- Frontend: React + Vite
- Auth: JWT + hash de senha (bcrypt)
- Infra local: Docker Compose

### Justificativa
- FastAPI acelera entrega de APIs investigativas e regras de negócio em camadas.
- PostgreSQL sustenta histórico temporal, snapshots e comparação entre execuções.
- React entrega UI limpa para investigação (dashboard, histórico, achados).
- Docker Compose simplifica setup e padroniza ambiente.
- AssumeRole via STS evita credenciais fixas no código.

## Estrutura

```
projeto-finops/
  backend/
    app/
      routers/        # auth, contas AWS, coleta, dashboard, achados
      services/       # coleta AWS e motor de diff
      models.py       # usuários, contas, snapshots, achados
      main.py
  frontend/
    src/
      pages/          # login, dashboard, contas, coleta, ec2, rds, histórico, achados
      services/api.js
  docker-compose.yml
```

## Funcionalidades da v1
- Login e cadastro de usuário da aplicação.
- Cadastro de contas AWS por AssumeRole.
- Coleta manual de EC2 e RDS.
- Persistência de snapshots por execução.
- Comparação com execução anterior (novos, removidos, alterados).
- Achados FinOps baseados em regra:
  - `new_resource`
  - `config_change`
  - `stopped_instance`
  - `missing_tag`
  - `growth_spike`
- Histórico por conta/serviço.
- Listagem investigativa de EC2 e RDS.

## Como subir

1. Entre na pasta:
```bash
cd /home/lix/relatorio/projeto-finops
```

2. Garanta credenciais AWS base no host (para o backend executar `sts:AssumeRole`):
```bash
aws sts get-caller-identity
```
Se esse comando falhar, configure antes:
```bash
aws configure
```

3. Suba os serviços:
```bash
docker compose up -d --build
```

4. Acesse:
- Frontend: http://localhost:5176
- Backend: http://localhost:8002
- Health: http://localhost:8002/health

## Fluxo recomendado
1. Registrar usuário na tela de login.
2. Em `Contas AWS`, salvar `Credenciais AWS Base` (Access Key/Secret/Session Token opcional).
3. Cadastrar conta AWS via Role ARN.
4. Executar teste da role na própria tela.
5. Executar coleta manual em `Coleta` para EC2/RDS.
6. Investigar:
   - Dashboard executivo
   - EC2 FinOps / RDS FinOps
   - Histórico de snapshots
   - Achados FinOps

## Segurança das credenciais no painel
- As credenciais AWS base são enviadas apenas para o backend.
- O backend armazena os campos criptografados no banco e nunca devolve os segredos para o frontend.
- Chaves não são escritas em arquivo do repositório, então não sobem para o GitHub por esse fluxo.
- Se você trocar o `SECRET_KEY` do backend, os segredos antigos podem deixar de ser descriptografáveis.

## Observações
- Auditoria de criador via CloudTrail é best effort e depende de retenção/permissão/evento disponível.
- O campo de auditoria em recursos pode refletir o ator de um evento recente associado ao recurso (CloudTrail), não necessariamente o criador original.
- Esta v1 é base para expansão futura (EBS, snapshots, NAT, ELB, S3, Lambda, EKS, custos por tag etc.).
- Prioridade da arquitetura: investigação e controle de crescimento/custo, não espelhar console AWS.

## Testes (pytest)

No backend:

```bash
cd /home/lix/relatorio/projeto-finops/backend
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
pytest -q
```

Cobertura inicial de testes:
- autenticação (registro/login)
- motor de comparação de snapshots (`diff_engine`)
- dashboard e filtros de achados
- execução de coleta com mocks (novos/removidos/alterados e criação de achados)

## Auditoria IAM

Nova página: `IAM Audit` (menu lateral)

O painel de auditoria IAM traz visão investigativa de identidade e credenciais:
- usuários IAM sem MFA
- total de usuários IAM
- usuários com Access Keys
- chaves ativas/inativas
- chave nunca utilizada
- chave sem uso recente
- chave antiga
- usuários sem login recente de console
- usuários sem política
- usuários com privilégios elevados (indício por policy admin)

Endpoint backend:
- `GET /api/iam-audit/{account_id}`
- Query params:
  - `access_key_old_days` (default: `90`)
  - `access_key_unused_days` (default: `45`)
  - `user_inactive_days` (default: `90`)
