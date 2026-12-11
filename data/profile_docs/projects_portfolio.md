# Portfolio de AI Engineering, LLMs, Cloud e Producao (GitHub: augdev1)

## 1. Copywriting Assistant Engine — Agente LangGraph + RAG + NeMo Guardrails (`langchain-copy_chat`)
- Repositorio: https://github.com/augdev1/langchain-copy_chat
- Stack: Python, FastAPI, LangGraph, PostgreSQL 16 + pgvector (768d), Redis 7, NVIDIA NeMo Guardrails, Google Gemini API, Docker.
- Destaque AI Engineer: Microsservico assincrono de agente conversacional multicanal (WhatsApp + Webhook HTTP) com maquina de estados LangGraph, busca semantica RAG no pgvector, Input/Output Rails (NeMo Guardrails), Human-in-the-Loop (HITL) e controle de concorrencia com Redis (distributed lock atomico via Lua Script, deduplicacao SET NX e debouncer).

## 2. Emporio da Musica — AI Agent & Evaluation Harness (`artefact_ai_fullstack`)
- Repositorio: https://github.com/augdev1/artefact_ai_fullstack
- Stack: Python, LangChain, LangGraph (`create_react_agent`), RAG, Pydantic, React, TypeScript, Evaluation Harness.
- Destaque AI Engineer + Frontend: Implementacao para desafio tecnico de AI Engineer Full Stack na Artefact. Agente ReAct com LangGraph, RAG sobre politicas internas, guardrails deterministicos pre-LLM, frontend React/TypeScript e evaluation harness automatizado com metricas sobre casos ground-truth.

## 3. FinDocs AI — Multimodal RAG & Document Intelligence (`RAG_AI_ASSISTANT`)
- Repositorio: https://github.com/augdev1/RAG_AI_ASSISTANT
- Stack: Python 3.11+, PostgreSQL 16 + pgvector (HNSW), Groq LPU (LLaMA 3.3 70B), Celery, Redis 7, Tesseract OCR, PDFPlumber, Docker Compose, Pydantic v2.
- Destaque AI Engineer + DevOps: Plataforma de inteligencia documental e RAG multimodal para auditoria de demonstrativos financeiros com workers distribuidos assincronos, OCR multimodal, indexacao vetorial HNSW e containerizacao completa.

## 4. Job Hunter Agent — LangGraph + Hybrid RAG + Eval Harness (este projeto)
- Stack: Python 3.12, FastAPI, LangGraph StateGraph, Google Gemini 2.5 Flash, `gemini-embedding-001` (768d), PostgreSQL 16 + pgvector (busca hibrida vetorial + full-text RRF), Pydantic v2, Docker, GitHub Actions CI/CD com Pre-Deploy Eval Gate.

## 5. Outros Projetos de IA Aplicada (LLMs & OCR)
- **Newsletter Financeira AI (`newsletter_financeira`)**: Agente autonomo com Agno e Groq/Llama 3.1 para analise diaria de mercado financeiro.
- **Pharma Agent (`pharmagent`)**: Pipeline OCR + LLM para extracao estruturada de receitas medicas.
- **FiscalIA Pro (`fiscal_nf_ai`)**: API FastAPI + IA containerizada para analise automatizada de lotes de XML de NF-e.

## 6. Projetos Complementares em Cloud (AWS/GCP), DevOps e Frontend
- **Event-Driven Order Engine (`Event-DrivenArchitecture_AWS_SNS_SQS`)**: AWS (SQS, SNS, DynamoDB, EventBridge, Lambda, S3 via LocalStack), FastAPI, React e Docker.
- **Enterprise BI, Data Engineering & AI Platform (`business_intelligence_data`)**: GCP BigQuery, dbt, Apache Airflow, FastAPI, pgvector, React 19, TypeScript, Docker Compose e GitHub Actions — inclui assistente de IA para consultas em linguagem natural sobre +448 mil registros.
- **Auth FastAPI IAM (`auth_fastapi_sql_jwt`)**: FastAPI, JWT, 2FA/TOTP (RFC 6238 / Google Authenticator) e SPA frontend.
