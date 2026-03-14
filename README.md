# MikroTik Troubleshooting Assistant

Assistente local/offline para leitura, diagnóstico e documentação técnica de ambientes MikroTik.

O projeto foi construído para operar 100% localmente:

- backend FastAPI local
- frontend React + Vite local
- dados demo locais
- relatórios locais
- backups locais
- sem dependência funcional de cloud, SaaS ou APIs externas

## Estrutura

```text
backend/     API, diagnósticos, conectores, relatórios e armazenamento local
frontend/    Interface web técnica para conexão, análise e geração de relatórios
data/        Datasets demo e estado local de sessões
reports/     Relatórios gerados localmente
backups/     Backups e exportações antes de mudanças
logs/        Logs locais da aplicação
docs/        Documentação técnica da arquitetura
tests/       Testes básicos do backend
scripts/     Scripts PowerShell para iniciar o ambiente local
```

## Fluxo do MVP

1. Conectar em um MikroTik real via API do RouterOS ou iniciar em modo demo.
2. Ler o estado do equipamento.
3. Analisar problemas comuns com um motor de diagnóstico explicável.
4. Traduzir o cenário para linguagem humana.
5. Gerar backup local da leitura atual.
6. Comparar snapshots antes e depois.
7. Gerar relatório técnico local em `JSON`, `Markdown` e `HTML`.

## Requisitos locais

- Python 3.11+ recomendado
- Node.js 20+ recomendado
- `pip` para dependências do backend
- `npm` para dependências do frontend

## Execução local

### Backend

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

### Scripts auxiliares

- `scripts\start_backend.ps1`
- `scripts\start_frontend.ps1`
- `scripts\start_demo.ps1`

## Endpoints principais

- `GET /api/health`
- `GET /api/sessions/datasets`
- `POST /api/sessions`
- `GET /api/sessions/{session_id}`
- `POST /api/sessions/{session_id}/refresh`
- `GET /api/sessions/{session_id}/diagnostics/{issue_id}`
- `POST /api/sessions/{session_id}/reports`
- `GET /api/sessions/{session_id}/compare`

## Modo demo local

Datasets demo ficam em `data/demo/` e permitem:

- testar a interface sem equipamento real
- disparar diagnósticos mínimos do MVP
- simular comparação antes/depois
- gerar relatórios locais

## Segurança

- credenciais não são gravadas em disco
- a senha do dispositivo real permanece apenas em memória para a sessão corrente
- backups e relatórios são gerados apenas localmente

## Observações

- A conexão real com MikroTik usa a biblioteca `routeros-api`.
- O funcionamento principal do produto não depende de internet.
- O modo demo foi preparado para permitir demonstração offline completa.

