# Portfolio de Projetos Reais de Backend, LLMs e AI Engineering (GitHub: augdev1)

## 1. Copywriting Assistant Engine (langchain-copy_chat)
- Repositorio: https://github.com/augdev1/langchain-copy_chat
- Stack: Python, FastAPI, LangGraph, PostgreSQL 16 + pgvector (768d), Redis 7, NVIDIA NeMo Guardrails, Google Gemini API, Docker, Evolution API (WhatsApp).
- Descricao: Microsservico assincrono multicanal (WhatsApp e Webhook HTTP) com maquina de estados LangGraph, RAG semantico sobre pgvector, protecao de concorrencia no Redis (deduplicacao SET NX, debouncer de mensagens fragmentadas, distributed lock atomico via Lua Script), seguranca cognitiva com NeMo Guardrails (Input/Output Rails), arquitetura Human-in-the-Loop (HITL) e seguranca criptografica com HMAC e RBAC.

## 2. Emporio da Musica - AI Agent & Evaluation Harness (artefact_ai_fullstack)
- Repositorio: https://github.com/augdev1/artefact_ai_fullstack
- Stack: Python, LangChain, LangGraph (`create_react_agent`), Pydantic, RAG, ETL SQLite, React, TypeScript, Evaluation Harness.
- Descricao: Agente conversacional corporativo desenvolvido para desafio tecnico de AI Engineer Full Stack na Artefact. Combina padrao ReAct com LangGraph, RAG sobre politicas internas, pipeline ETL automatizado, guardrails deterministicos pre-LLM, persistencia multi-turno e evaluation harness automatizado com pontuacao sobre casos ground-truth.

## 3. FinDocs AI - Enterprise Document Intelligence & Multimodal RAG (RAG_AI_ASSISTANT)
- Repositorio: https://github.com/augdev1/RAG_AI_ASSISTANT
- Stack: Python 3.11+, PostgreSQL 16 + pgvector (indexacao HNSW), Groq LPU (LLaMA 3.3 70B), Celery, Redis 7, Flask 3 REST API, Pydantic v2, Django 5, Tesseract OCR, PDFPlumber, Docker Compose.
- Descricao: Plataforma corporativa de inteligencia documental e RAG multimodal para auditoria contabil, extracao estruturada de faturas e analise de demonstrativos financeiros (DRE, DFC), construida com Clean Architecture, workers assincronos distribuidos e deduplicacao criptografica.

## 4. Event-Driven Order Processing Engine (Event-DrivenArchitecture_AWS_SNS_SQS)
- Repositorio: https://github.com/augdev1/Event-DrivenArchitecture_AWS_SNS_SQS
- Stack: Python, FastAPI, AWS SQS, SNS, DynamoDB, EventBridge, Lambda, S3, LocalStack, React, Docker.
- Descricao: Motor de processamento de pedidos orientado a eventos (Event-Driven Architecture - EDA) inspirado no iFood, com processamento assincrono serverless emulado via LocalStack e Docker.

## 5. Enterprise BI, Data Engineering & AI Platform (business_intelligence_data)
- Repositorio: https://github.com/augdev1/business_intelligence_data
- Stack: Python 3.11+, Google BigQuery (GCP), dbt (Star Schema), Apache Airflow, FastAPI, PostgreSQL + pgvector, React 19, TypeScript, Docker Compose, GitHub Actions.
- Descricao: Plataforma completa de Engenharia de Dados, BI e IA sobre dataset real da Olist (+448 mil registros), incluindo Data Warehouse em nuvem no BigQuery, transformacoes dbt, orquestracao Airflow e assistente de IA para consultas em linguagem natural.

## 6. Auth FastAPI - IAM, JWT & 2FA TOTP (auth_fastapi_sql_jwt)
- Repositorio: https://github.com/augdev1/auth_fastapi_sql_jwt
- Stack: Python, FastAPI, SQLAlchemy, Alembic, JWT, TOTP 2FA (RFC 6238 / Google Authenticator).
- Descricao: API de autenticacao segura focada em IAM com login em duas etapas, geracao dinamica de QR Code para pareamento no Google Authenticator, tokens temporarios e defesa em profundidade.

## 7. F1 Data Pipeline (f1-etl-postgres-airflow)
- Repositorio: https://github.com/augdev1/f1-etl-postgres-airflow
- Stack: Python 3.12+, pandas, SQLAlchemy Core, PostgreSQL, Apache Airflow 3.x, Metabase, Docker Compose.
- Descricao: Pipeline ETL modular e idempotente para extracao, transformacao e carga de dados historicos da Formula 1 com orquestracao via Airflow 3.x.

## 8. Outros Projetos de Backend e IA Aplicada
- **FiscalIA Pro (`fiscal_nf_ai`)**: API FastAPI containerizada para processamento em lote de arquivos XML de NF-e, geracao de relatorios Excel e resumos analiticos via IA.
- **Anhangua (`anhangua_proj`)**: Backend Python/FastAPI para agregacao de alertas de desmatamento e queimadas via satelites (NASA FIRMS, Global Forest Watch) com clusterizacao de areas criticas.
- **Pharma Agent (`pharmagent`)**: Assistente de IA com leitura OCR de receitas medicas e interpretacao estruturada via LLM.
- **Newsletter Financeira AI (`newsletter_financeira`)**: Agente autonomo com framework Agno e Groq/Llama 3.1 para geracao e envio diario automatizado de boletins financeiros.
- **Job Hunter Agent (este projeto)**: Backend FastAPI + LangGraph StateGraph + Gemini 2.5 Flash + PostgreSQL/pgvector RAG hibrido + Eval Harness + CI/CD GitHub Actions.
