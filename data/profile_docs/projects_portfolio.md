# Portfolio de AI Engineering, LLMs, Cloud e Producao (GitHub: augdev1)

## 1. Copywriting Assistant Engine — Agente LangGraph + RAG + NeMo Guardrails
- Link: https://github.com/augdev1/langchain-copy_chat
- Stack: Python, FastAPI, LangGraph, PostgreSQL 16 + pgvector (768d), Redis 7, NVIDIA NeMo Guardrails, Google Gemini API, Docker.
- Destaque AI Engineer: Microsservico assincrono de agente conversacional multicanal (WhatsApp + Webhook HTTP) com maquina de estados LangGraph, busca semantica RAG no pgvector, Input/Output Rails (NeMo Guardrails), Human-in-the-Loop (HITL) e controle de concorrencia com Redis (distributed lock atomico via Lua Script, deduplicacao SET NX e debouncer).

## 2. Emporio da Musica — AI Agent & Evaluation Harness
- Link: https://github.com/augdev1/artefact_ai_fullstack
- Stack: Python, LangChain, LangGraph (`create_react_agent`), RAG, Pydantic, React, TypeScript, Evaluation Harness.
- Destaque AI Engineer + Frontend: Implementacao para desafio tecnico de AI Engineer Full Stack na Artefact. Agente ReAct com LangGraph, RAG sobre politicas internas, guardrails deterministicos pre-LLM, frontend React/TypeScript e evaluation harness automatizado com metricas sobre casos ground-truth.

## 3. Enterprise BI, Data Engineering & AI Platform (Olist E-Commerce)
- Link: https://github.com/augdev1/business_intelligence_data
- Stack: Python 3.11+, GCP BigQuery, dbt (Star Schema), Apache Airflow, FastAPI, PostgreSQL + pgvector, React 19, TypeScript, Docker Compose, GitHub Actions.
- Destaque AI + GCP + DevOps + Frontend: Plataforma completa de Engenharia de Dados, BI e IA sobre +448 mil registros reais, com Data Warehouse no BigQuery, transformacoes dbt, orquestracao Airflow, assistente de IA para consultas em linguagem natural sobre pgvector, interface React 19/TypeScript e CI/CD no GitHub Actions.

## 4. Event-Driven Order Processing Engine (AWS EDA)
- Link: https://github.com/augdev1/Event-DrivenArchitecture_AWS_SNS_SQS
- Stack: Python, FastAPI, AWS (SQS, SNS, DynamoDB, EventBridge, Lambda, S3), LocalStack, React, Docker.
- Destaque Cloud AWS + Backend + Frontend: Motor de processamento de pedidos orientado a eventos (Event-Driven Architecture) com processamento assincrono serverless emulado via LocalStack e Docker.

## 5. Outros Projetos Reais em IA Aplicada, Backend e Data Pipelines
- **FiscalIA Pro** — Link: https://github.com/augdev1/fiscal_nf_ai | Stack: Python, FastAPI, Docker, IA Generativa. API containerizada para processamento em lote de arquivos XML de NF-e, relatorios Excel e resumos analiticos via IA.
- **Newsletter Financeira AI** — Link: https://github.com/augdev1/newsletter_financeira | Stack: Python, Agno, Groq (Llama 3.1). Agente autonomo diario para coleta, analise de mercado financeiro e envio automatizado por e-mail.
- **Pharma Agent** — Link: https://github.com/augdev1/pharmagent | Stack: Python, OCR, LLM. Assistente de IA com leitura OCR de receitas medicas e interpretacao estruturada via LLM.
- **Auth FastAPI IAM (JWT & 2FA)** — Link: https://github.com/augdev1/auth_fastapi_sql_jwt | Stack: Python, FastAPI, SQLAlchemy, Alembic, JWT, TOTP 2FA (RFC 6238 / Google Authenticator). API de autenticacao segura com login em 2 etapas e SPA frontend.
- **F1 Data Pipeline** — Link: https://github.com/augdev1/f1-etl-postgres-airflow | Stack: Python 3.12, pandas, SQLAlchemy Core, PostgreSQL, Apache Airflow 3.x, Metabase, Docker Compose. Pipeline ETL modular e idempotente.
- **Anhangua** — Link: https://github.com/augdev1/anhangua_proj | Stack: Python, FastAPI. Backend para agregacao de alertas de desmatamento e queimadas via satelites (NASA FIRMS, Global Forest Watch) com clusterizacao.
