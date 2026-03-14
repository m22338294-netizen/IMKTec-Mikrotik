# Arquitetura do MVP

## Visao geral

O projeto foi desenhado para operar 100% localmente em notebook de tecnico:

- `backend/` expõe a API local em FastAPI
- `frontend/` entrega a interface local em React + Vite
- `data/demo/` guarda snapshots simulados para uso offline
- `data/runtime/sessions/` persiste sessoes locais e historico de snapshots
- `reports/` recebe relatórios locais em `json`, `md` e `html`
- `backups/` recebe backups locais e exportacoes normalizadas
- `logs/` guarda logs locais do backend

## Backend

### Camadas

- `app/api/`
  - rotas HTTP
  - dependencia para recuperar o `SessionService`
- `app/services/`
  - orquestracao de sessao, backup, comparacao e relatorio
  - conectores demo e MikroTik real
- `app/analyzers/`
  - motor de diagnostico explicavel e orientado a regras
- `app/storage/`
  - persistencia local em arquivos JSON
- `app/reporting/`
  - renderizacao local dos relatorios
- `app/models/`
  - modelos de dominio compartilhados pelo backend

### Fluxo principal

1. A API recebe um pedido de conexao.
2. O `SessionService` escolhe o conector adequado.
3. O conector coleta um `DeviceSnapshot`.
4. O `DiagnosisEngine` gera diagnosticos e resumo humano.
5. O `BackupService` grava backup local do snapshot.
6. O `FileRepository` persiste sessao, snapshot e analise.
7. O frontend consome o bundle e apresenta explicacoes.

### Conectores

- `DemoConnector`
  - carrega snapshots de `data/demo/`
  - habilita fluxo offline completo
- `MikroTikConnector`
  - usa `routeros-api`
  - coleta interfaces, bridge, VLAN, rotas, DHCP, DNS, NAT, firewall e conectividade basica

### Diagnosticos do MVP

- WAN sem IP
- rota default ausente
- DNS ausente
- DNS sem resposta
- NAT de saida ausente
- NAT inconsistente
- DHCP server sem gateway coerente
- DHCP pool inconsistente
- bridge sem porta esperada
- VLAN criada sem associacao correta
- LAN e WAN potencialmente invertidas
- firewall potencialmente bloqueando trafego relevante

## Frontend

O frontend foi mantido enxuto para priorizar produtividade do tecnico:

- `pages/ConnectionPage`
  - conexao demo ou real
- `pages/AnalysisPage`
  - resumo humano, lista de diagnosticos, detalhe e comparacao
- `pages/ReportPage`
  - geracao e visualizacao do relatorio local

## Persistencia e seguranca

- credenciais do MikroTik nao vao para disco
- a senha fica apenas em memoria para a sessao ativa
- sessoes, snapshots e relatorios sao locais
- o fluxo basico nao depende de internet

## Pontos de extensao

- novos conectores para outros fabricantes
- mais regras de diagnostico por servico
- aplicacao assistida de correcoes com confirmacao explicita
- rollback guiado a partir dos snapshots e exports locais

