import type { SeniorityLevel } from "../types/api";

export interface RolePreset {
  id: string;
  label: string;
  subtitle: string;
  queries: string[];
  disallowedSeniorities: SeniorityLevel[];
  candidateTemplate: string;
  portfolioTemplate: string;
}

export const IT_ROLE_PRESETS: RolePreset[] = [
  {
    id: "ai-engineer",
    label: "AI Engineer / LLM",
    subtitle: "LangGraph, RAG, pgvector, Gemini, FastAPI, AWS/GCP",
    queries: [
      "vaga ai engineer junior remoto",
      "vaga engenheiro de ia llm rag langgraph junior remoto",
    ],
    disallowedSeniorities: ["pleno", "senior"],
    candidateTemplate: `# Perfil do Candidato: AI Engineer

## Foco Principal (100% Prioritario)
AI Engineer / LLM Engineer (Estagio, Trainee ou Junior).
Objetivo: construcao de agentes autonomos, pipelines RAG, orquestracao com LangGraph/LangChain/Agno, avaliacao (Eval Harness) e deploy em producao.

## Core Stack
- Python 3.12, FastAPI, Pydantic v2, SQLAlchemy async
- LangGraph, LangChain, Agno, RAG hibrido, PostgreSQL + pgvector
- Google Gemini, Groq LPU, NVIDIA NeMo Guardrails, Eval Harness
- Complementos: React/TypeScript, Docker, GitHub Actions, AWS (SQS/SNS/Lambda/S3), GCP (BigQuery)`,
    portfolioTemplate: `# Portfolio de Projetos AI Engineering

## 1. Agente LangGraph + RAG + pgvector
- Stack: Python, FastAPI, LangGraph, PostgreSQL pgvector, Docker, GitHub Actions.
- Descricao: Orquestracao deterministica de agentes com busca hibrida, contratos Pydantic v2 e Eval Harness.`,
  },
  {
    id: "backend-python",
    label: "Backend Python",
    subtitle: "FastAPI, Django, PostgreSQL, Redis, Docker, APIs REST",
    queries: [
      "vaga desenvolvedor backend python junior remoto fastapi",
      "vaga dev python junior remoto postgresql docker",
    ],
    disallowedSeniorities: ["pleno", "senior"],
    candidateTemplate: `# Perfil do Candidato: Desenvolvedor Backend Python

## Foco Principal
Desenvolvedor Backend Python (Estagio, Trainee ou Junior) focado em APIs RESTful, microsservicos, bancos relacionais e mensageria.

## Stack Tecnica
- Python 3.11+, FastAPI, Django, Flask, Pydantic v2
- PostgreSQL, SQLAlchemy, Alembic, Redis, Celery
- Docker, Docker Compose, Git, Pytest, GitHub Actions, AWS/GCP`,
    portfolioTemplate: `# Portfolio Backend Python

## 1. API RESTful Assincrona com FastAPI e PostgreSQL
- Stack: Python, FastAPI, SQLAlchemy async, Alembic, Docker, Pytest.
- Descricao: Servicos escalaveis com autenticacao JWT, paginacao, testes automatizados e CI/CD.`,
  },
  {
    id: "fullstack-ts",
    label: "Full-Stack React / Node",
    subtitle: "React, TypeScript, Next.js, Node.js, PostgreSQL, Tailwind",
    queries: [
      "vaga desenvolvedor fullstack react typescript junior remoto",
      "vaga desenvolvedor frontend react nextjs junior remoto",
    ],
    disallowedSeniorities: ["pleno", "senior"],
    candidateTemplate: `# Perfil do Candidato: Desenvolvedor Full-Stack TypeScript

## Foco Principal
Desenvolvedor Full-Stack ou Frontend (Estagio, Trainee ou Junior) com foco em aplicacoes web modernas em React, TypeScript e Node.js.

## Stack Tecnica
- TypeScript, JavaScript ES2022, React, Next.js, Tailwind CSS
- Node.js, Express/NestJS, APIs REST, PostgreSQL, Prisma
- Docker, Git, GitHub Actions, testes unitarios e E2E`,
    portfolioTemplate: `# Portfolio Full-Stack Web

## 1. Aplicacao Web Full-Stack com React e TypeScript
- Stack: React, TypeScript, Tailwind CSS, Node.js, PostgreSQL, Docker.
- Descricao: Dashboard responsivo com integracao REST, gerenciamento de estado e deploy containerizado.`,
  },
  {
    id: "devops-cloud",
    label: "DevOps / Cloud",
    subtitle: "Docker, Kubernetes, Terraform, AWS, GCP, CI/CD",
    queries: [
      "vaga devops cloud junior remoto docker aws",
      "vaga sre analista cloud junior remoto terraform github actions",
    ],
    disallowedSeniorities: ["pleno", "senior"],
    candidateTemplate: `# Perfil do Candidato: DevOps / Cloud Engineer

## Foco Principal
DevOps / Cloud Engineer Junior (ou Estagio/Trainee) focado em containers, CI/CD, automacao e infraestrutura em nuvem AWS/GCP.

## Stack Tecnica
- Docker, Docker Compose, Linux, Bash, Python
- GitHub Actions, CI/CD, pipelines de build e smoke tests
- AWS (EC2, S3, Lambda, SQS/SNS, IAM), GCP (BigQuery, Cloud Run), Terraform`,
    portfolioTemplate: `# Portfolio DevOps e Cloud

## 1. Esteira CI/CD e Infraestrutura Containerizada
- Stack: Docker, GitHub Actions, AWS, GCP, Linux, Python.
- Descricao: Automacao de testes, build de imagens multi-stage e verificacao automatizada de deploy.`,
  },
  {
    id: "data-engineer",
    label: "Data Engineer",
    subtitle: "Python, SQL, Airflow, dbt, BigQuery, PostgreSQL, ETL",
    queries: [
      "vaga engenheiro de dados junior remoto python sql airflow",
      "vaga data engineer junior remoto dbt bigquery",
    ],
    disallowedSeniorities: ["pleno", "senior"],
    candidateTemplate: `# Perfil do Candidato: Engenheiro de Dados

## Foco Principal
Engenheiro de Dados / Analytics Engineer (Estagio, Trainee ou Junior) com foco em pipelines ETL/ELT, modelagem dimensional e nuvem.

## Stack Tecnica
- Python, SQL avancado, pandas, PostgreSQL, BigQuery (GCP)
- Apache Airflow, dbt (Star Schema), Metabase, Docker
- GitHub Actions, qualidade de dados e pipelines idempotentes`,
    portfolioTemplate: `# Portfolio Engenharia de Dados

## 1. Pipeline ETL/ELT com Airflow, dbt e BigQuery
- Stack: Python, Apache Airflow, dbt, Google BigQuery, PostgreSQL, Docker.
- Descricao: Ingestao modular e transformacoes analiticas sobre grandes volumes de dados.`,
  },
];
