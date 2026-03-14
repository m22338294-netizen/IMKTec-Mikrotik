# Datasets demo

Os arquivos `*.json` desta pasta nao possuem comentarios embutidos porque o formato JSON padrao nao aceita comentario sem quebrar a leitura da aplicacao.

## Arquivos

- `catalog.json`
  - lista os datasets exibidos na tela de conexao
- `broken_office.json`
  - cenario propositalmente quebrado para disparar os diagnosticos minimos do MVP
- `healthy_after_fix.json`
  - cenario saudavel para comparar antes e depois
- `no_dns_branch.json`
  - cenario com conectividade IP, mas sem DNS configurado
- `*.rsc`
  - exportacoes textuais de apoio usadas pelo modo demo

## Como ler os snapshots

- `system`
  - identificacao e saude basica do equipamento
- `interfaces`, `bridges`, `vlans`
  - topologia L2 e interfaces logicas
- `ip_addresses`, `routes`
  - topologia L3 e encaminhamento
- `dhcp_*`, `dns`
  - servicos de distribuicao e resolucao
- `nat_rules`, `firewall_rules`
  - regras que afetam acesso e navegacao
- `connectivity_checks`
  - simulacao de validacoes de conectividade

## Motivo do README paralelo

Como o pedido foi comentar o projeto inteiro, este arquivo cobre justamente a parte que nao pode receber comentario dentro do proprio arquivo sem invalidar o JSON.

