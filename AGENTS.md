---
description: Diretrizes operacionais do projeto Job Hunter Agent com Docker Compose na VM Docker-Ubuntu.
---

# Regras do Workspace: Job Hunter Agent

## Sincronizacao Automatica dos Containers (API e Front-end)

Sempre que houver alteracoes no projeto (ou quando o usuario avisar que editou arquivos) e o daemon Docker estiver acessivel, atualize os containers afetados automaticamente ao final da tarefa sem esperar o usuario pedir:

1. **Alteracoes apenas de ambiente ou compose** (ex.: `.env`, `docker-compose.yml`, ou quando o usuario avisar que atualizou variaveis de ambiente):
   - Execute: `docker compose up -d --force-recreate api`
2. **Alteracoes em codigo da API, migracoes, dependencias ou perfil RAG** (ex.: `src/`, `alembic/`, `pyproject.toml`, `Dockerfile`, `data/profile_docs/`):
   - Execute: `docker compose up -d --build api`
3. **Alteracoes no Front-end** (ex.: `frontend/src/index.css`, `frontend/src/`, `frontend/nginx.conf`, `frontend/Dockerfile`, `frontend/package.json`):
   - Execute: `docker compose up -d --build frontend`
   - Confirme que `GET http://127.0.0.1:5173/` retorna HTTP 200.
4. **Verificacao pos-atualizacao e higiene de disco na VM:**
   - Confirme que `GET http://127.0.0.1:8010/health` retorna HTTP 200 com `status: "ok"` e `database: "connected"`.
   - Apos qualquer `--build`, execute `docker builder prune -f` para evitar esgotamento de disco na VM `Docker-Ubuntu`.
5. **Restricoes de ambiente na VM `Docker-Ubuntu`:**
   - Mantenha o banco na porta `5434` (`POSTGRES_PORT`), a API na porta `8010` (`API_PORT`) e o front-end na porta `5173` (`FRONTEND_PORT`) para nao conflitar com outros containers da VM (`5432`, `5433`, `8000`).
   - Se a VM/Docker nao estiver em execucao no momento, informe o usuario em vez de falhar silenciosamente.
