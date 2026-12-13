export type SeniorityLevel =
  | "estagio"
  | "trainee"
  | "junior"
  | "pleno"
  | "senior"
  | "nao_informado";

export type WorkModel = "remoto" | "hibrido" | "presencial" | "nao_informado";

export type ApplicationStatus = "new" | "saved" | "applied" | "discarded";

export type HuntRunStatus = "queued" | "running" | "completed" | "failed";

export interface HealthResponse {
  status: "ok" | "degraded";
  database: "connected" | "disconnected";
  version: string;
}

export type SearchSource = "all" | "linkedin" | "gupy" | "indeed" | "greenhouse";

export interface HuntTriggerRequest {
  queries?: string[];
  sources?: SearchSource[];
  disallowed_seniorities?: SeniorityLevel[];
  allowed_onsite_regions?: string[];
  min_notify_score?: number;
}

export interface HuntTriggerResponse {
  run_id: string;
  status: HuntRunStatus;
  queries: string[];
}

export interface DiscardedJobSummary {
  url: string;
  stage: string;
  reason: string;
}

export interface HuntStatusResponse {
  run_id: string;
  status: HuntRunStatus;
  queries: string[];
  collected_count: number;
  deduplicated_count: number;
  filtered_count: number;
  approved_count: number;
  notified_count: number;
  discarded_jobs?: DiscardedJobSummary[];
  error_message: string | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
}

export interface HuntListResponse {
  items: HuntStatusResponse[];
  total: number;
}

export interface MatchResult {
  score: number;
  is_compatible: boolean;
  matched_skills: string[];
  missing_gaps: string[];
  resume_highlights: string[];
  reasoning: string;
}

export interface JobSummaryResponse {
  id: string;
  run_id: string | null;
  title: string;
  company: string;
  url: string;
  seniority: SeniorityLevel;
  work_model: WorkModel;
  location: string | null;
  score: number;
  is_compatible: boolean;
  application_status: ApplicationStatus;
  notified: boolean;
  created_at: string;
}

export interface JobListResponse {
  items: JobSummaryResponse[];
  total: number;
  limit: number;
  offset: number;
}

export interface JobDetailResponse {
  id: string;
  run_id: string | null;
  title: string;
  company: string;
  url: string;
  seniority: SeniorityLevel;
  work_model: WorkModel;
  location: string | null;
  required_skills: string[];
  eliminatory_requirements: string[];
  match_result: MatchResult;
  missing_gaps: string[];
  resume_highlights: string[];
  application_status: ApplicationStatus;
  notified: boolean;
  created_at: string;
  updated_at: string;
}

export interface JobStatusUpdateResponse {
  id: string;
  application_status: ApplicationStatus;
  updated_at: string;
}

export interface ProfileDocumentSchema {
  filename: string;
  content: string;
}

export interface ProfileConfigResponse {
  documents: ProfileDocumentSchema[];
  indexed_chunks: number;
  default_search_queries: string[];
  disallowed_seniorities: string[];
  allowed_onsite_regions: string[];
  min_notify_score: number;
}

export interface ProfileUpdateRequest {
  candidate_profile: string;
  projects_portfolio: string;
  reingest: boolean;
}

export interface ProfileUpdateResponse {
  saved_files: string[];
  indexed_chunks: number;
}

export interface SourceCountSchema {
  domain: string;
  count: number;
}

export interface BreakdownItemSchema {
  label: string;
  count: number;
}

export interface ObservabilitySummaryResponse {
  total_runs: number;
  completed_runs: number;
  failed_runs: number;
  running_runs: number;
  total_jobs: number;
  compatible_jobs: number;
  approved_jobs: number;
  avg_score: number;
  avg_hunt_duration_seconds: number;
  indexed_profile_chunks: number;
  llm_model: string;
  embedding_model: string;
  search_provider: string;
  observability_provider: string;
  top_sources: SourceCountSchema[];
  seniority_breakdown: BreakdownItemSchema[];
  work_model_breakdown: BreakdownItemSchema[];
  status_breakdown: BreakdownItemSchema[];
  recent_runs: HuntStatusResponse[];
}

export interface TailoredProjectItem {
  name: string;
  repository_url: string | null;
  stack: string[];
  impact_bullets: string[];
}

export interface TailoredResumeResponse {
  id: string;
  job_id: string;
  headline: string;
  professional_summary: string;
  ats_keywords: string[];
  highlighted_skills: string[];
  tailored_projects: TailoredProjectItem[];
  cover_note: string;
  markdown_resume: string;
  ats_score: number;
  audit_warnings: string[];
  model_used: string;
  cached: boolean;
  isolated_key_active: boolean;
  created_at: string;
  updated_at: string;
}
