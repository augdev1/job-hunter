# Portfolio de AI Engineering, LLMs, Cloud e Sistemas (GitHub: augdev1)

## 1. Motor Multi-Tenant Assincrono de Atendimento e Pedidos
- Link: https://github.com/augdev1/Motor-Multi-Tenant-Assincrono-para-WhatsApp
- Stack: Python 3.12, FastAPI, PostgreSQL (pgvector), Redis, LangGraph, Docker, Caddy SSL, Pytest.
- Descricao: Sistema distribuido multi-tenant com isolamento logico por UUID, filas Producer/Worker no Redis (`BLMOVE`, Dead-Letter Queues, debounce de mensagens e locks distribuidos) e autenticacao criptografica HMAC. Fluxos de decisao deterministicos em LangGraph, busca semantica em PostgreSQL/pgvector, validacao multimodal de comprovantes bancarios via visao computacional, trilha de auditoria JSON, 35 testes automatizados em Pytest e deploy via Docker/Caddy SSL.

## 2. Plataforma de BI & Assistente Analitico (Text-to-SQL & Dashboard)
- Link: https://github.com/augdev1/business_intelligence_data
- Stack: Python, FastAPI, React, TypeScript, PostgreSQL (pgvector), GCP BigQuery, LangChain, dbt, Apache Airflow, Docker Compose, GitHub Actions.
- Descricao: Aplicacao full-stack que traduz consultas de negocio em queries SQL parametrizadas e seguras (Text-to-SQL) sobre bases relacionais e GCP BigQuery (+448 mil registros reais), com indexacao vetorial de schemas no pgvector e interface em React para acompanhamento de indicadores em tempo real.

## 3. PharmAgent — Sistema de Validacao e Processamento Documental
- Link: https://github.com/augdev1/pharmagent
- Stack: Python, FastAPI, LangChain, Tool Calling, OCR/Visao Computacional, Pydantic.
- Descricao: Servico de extracao estruturada de documentos via OCR/Visao computacional e integracao com ferramentas externas (Tool Calling), garantindo integridade dos dados por contratos tipados em Pydantic e regras de validacao deterministicas.

## 4. Emporio da Musica — AI Agent & Evaluation Harness
- Link: https://github.com/augdev1/artefact_ai_fullstack
- Stack: Python, LangChain, LangGraph (`create_react_agent`), RAG, Pydantic, React, TypeScript, Evaluation Harness.
- Descricao: Agente conversacional ReAct em LangGraph para desafio tecnico de AI Engineer Full Stack na Artefact, combinando RAG sobre politicas internas, guardrails deterministicos pre-LLM, frontend React/TypeScript e evaluation harness automatizado com metricas sobre casos ground-truth.

## 5. Arquitetura Orientada a Eventos & Mensageria Resiliente (AWS SNS & SQS)
- Link: https://github.com/augdev1/Event-DrivenArchitecture_AWS_SNS_SQS
- Stack: Python, Node.js, FastAPI, AWS SNS, AWS SQS, Pub/Sub, DLQ, DynamoDB, EventBridge, Lambda, S3, LocalStack, React, Docker.
- Descricao: Infraestrutura de mensageria assincrona baseada em Pub/Sub para desacoplamento de servicos, aplicando politicas de retentativa e isolamento de falhas com Dead Letter Queues (DLQ).

## 6. Copywriting Assistant Engine — Agente LangGraph + RAG + NeMo Guardrails
- Link: https://github.com/augdev1/langchain-copy_chat
- Stack: Python, FastAPI, LangGraph, PostgreSQL 16 + pgvector (768d), Redis 7, NVIDIA NeMo Guardrails, Google Gemini API, Docker.
- Descricao: Microsservico assincrono multicanal (WhatsApp + Webhook HTTP) com maquina de estados LangGraph, RAG semantico no pgvector, Input/Output Rails (NeMo Guardrails) e Human-in-the-Loop (HITL).

## 7. Experiencia Pratica & Outros Projetos Reais
- **Projeto ANHANGA — Plataforma de Monitoramento & Integracao de Dados (3o Lugar Feira Inovatech 2026 — FAMETRO)** — Link: https://github.com/augdev1/anhangua_proj | Stack: Python, FastAPI, APIs REST, Modelagem Relacional. Integracao continua de telemetria em tempo real via APIs publicas da NASA (FIRMS) e Global Forest Watch.
- **FiscalIA Pro** — Link: https://github.com/augdev1/fiscal_nf_ai | Stack: Python, FastAPI, Docker, IA Generativa. Processamento em lote de XML de NF-e e resumos analiticos via IA.
- **Newsletter Financeira AI** — Link: https://github.com/augdev1/newsletter_financeira | Stack: Python, Agno, Groq (Llama 3.1). Agente autonomo diario para analise de mercado financeiro.
- **Auth FastAPI IAM (JWT & 2FA)** — Link: https://github.com/augdev1/auth_fastapi_sql_jwt | Stack: Python, FastAPI, SQLAlchemy, Alembic, JWT, TOTP 2FA (Google Authenticator).
- **F1 Data Pipeline** — Link: https://github.com/augdev1/f1-etl-postgres-airflow | Stack: Python 3.12, pandas, SQLAlchemy Core, PostgreSQL, Apache Airflow 3.x, Metabase, Docker Compose.
