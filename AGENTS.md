---
description: Diretrizes operacionais do projeto Job Hunter Agent com Docker Compose na VM Docker-Ubuntu.
---

# Regras do Workspace: Job Hunter Agent

## Sincronizacao Automatica do Container da API

Sempre que houver alteracoes relacionadas ao servico da API neste projeto e o daemon Docker estiver acessivel, atualize o container `job-hunter-api` automaticamente ao final da tarefa sem esperar o usuario pedir:

1. **Alteracoes apenas de ambiente ou compose** (ex.: `.env`, `docker-compose.yml`, ou quando o usuario avisar que atualizou variaveis de ambiente):
   - Execute: `docker compose up -d --force-recreate api`
2. **Alteracoes em codigo, migracoes, dependencias ou imagem** (ex.: `src/`, `alembic/`, `pyproject.toml`, `Dockerfile`, `data/profile_docs/`):
   - Execute: `docker compose up -d --build api`
3. **Verificacao pos-atualizacao:**
   - Confirme que `GET http://127.0.0.1:8010/health` retorna HTTP 200 com `status: "ok"` e `database: "connected"`.
4. **Restricoes de ambiente na VM `Docker-Ubuntu`:**
   - Mantenha o banco na porta `5434` (`POSTGRES_PORT`) e a API na porta `8010` (`API_PORT`) para nao conflitar com outros containers da VM (`5432`, `5433`, `8000`).
   - Se a VM/Docker nao estiver em execucao no momento, informe o usuario em vez de falhar silenciosamente.
