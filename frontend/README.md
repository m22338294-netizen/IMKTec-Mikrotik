# Frontend

Este diretório concentra a interface local do assistente.

## Observacao sobre comentarios

Nem todo arquivo aqui aceita comentario embutido sem quebrar a ferramenta que o consome:

- `package.json`
  - JSON puro, nao aceita comentario
- `tsconfig.json`
  - aceita comentarios no formato JSONC e por isso foi documentado inline
- `.env.example`
  - aceita comentario em linha com `#`

Para compensar a limitacao do `package.json`, este README descreve o papel de cada arquivo de configuracao.

## Arquivos principais

- `package.json`
  - dependencias e scripts do frontend
- `vite.config.ts`
  - configuracao do servidor de desenvolvimento
- `src/App.tsx`
  - composicao principal das telas
- `src/hooks/useAssistant.ts`
  - fluxo central de estado e chamadas para a API
- `src/services/api.ts`
  - cliente HTTP local
- `src/types/api.ts`
  - contratos consumidos pelos componentes

