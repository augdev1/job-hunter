import type {
  ApplicationStatus,
  HealthResponse,
  HuntListResponse,
  HuntStatusResponse,
  HuntTriggerRequest,
  HuntTriggerResponse,
  JobDetailResponse,
  JobListResponse,
  JobStatusUpdateResponse,
  ObservabilitySummaryResponse,
  ProfileConfigResponse,
  ProfileUpdateRequest,
  ProfileUpdateResponse,
  SeniorityLevel,
  TailoredResumeResponse,
  WorkModel,
} from "../types/api";

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ?? "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    const text = await response.text().catch(() => "");
    throw new Error(`HTTP ${response.status}: ${text || response.statusText}`);
  }
  return (await response.json()) as T;
}

export function extractDomain(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return "fonte-externa";
  }
}

export interface JobsQueryParams {
  limit?: number;
  offset?: number;
  run_id?: string | null;
  min_score?: number | null;
  seniority?: SeniorityLevel | "" | null;
  work_model?: WorkModel | "" | null;
  is_compatible?: boolean | null;
}

export const api = {
  getHealth: () => request<HealthResponse>("/health"),

  listHunts: (limit = 20, offset = 0) =>
    request<HuntListResponse>(`/api/v1/hunts?limit=${limit}&offset=${offset}`),

  triggerHunt: (payload: HuntTriggerRequest) =>
    request<HuntTriggerResponse>("/api/v1/hunts/trigger", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getHuntStatus: (runId: string) =>
    request<HuntStatusResponse>(`/api/v1/hunts/${runId}`),

  listJobs: (params: JobsQueryParams = {}) => {
    const search = new URLSearchParams();
    if (params.limit !== undefined) search.set("limit", String(params.limit));
    if (params.offset !== undefined) search.set("offset", String(params.offset));
    if (params.run_id) search.set("run_id", params.run_id);
    if (params.min_score !== undefined && params.min_score !== null) {
      search.set("min_score", String(params.min_score));
    }
    if (params.seniority) search.set("seniority", params.seniority);
    if (params.work_model) search.set("work_model", params.work_model);
    if (params.is_compatible !== undefined && params.is_compatible !== null) {
      search.set("is_compatible", String(params.is_compatible));
    }
    const qs = search.toString();
    return request<JobListResponse>(`/api/v1/jobs${qs ? `?${qs}` : ""}`);
  },

  listJobsRegionalMatch: (params: JobsQueryParams & { region?: string } = {}) => {
    const search = new URLSearchParams();
    search.set("region", params.region?.trim() || "manaus");
    if (params.limit !== undefined) search.set("limit", String(params.limit));
    if (params.offset !== undefined) search.set("offset", String(params.offset));
    if (params.min_score !== undefined && params.min_score !== null) {
      search.set("min_score", String(params.min_score));
    }
    if (params.seniority) search.set("seniority", params.seniority);
    if (params.is_compatible !== undefined && params.is_compatible !== null) {
      search.set("is_compatible", String(params.is_compatible));
    }
    return request<JobListResponse>(`/api/v1/jobs/regional-match?${search.toString()}`);
  },

  getJobDetail: (jobId: string) =>
    request<JobDetailResponse>(`/api/v1/jobs/${jobId}`),

  updateJobStatus: (jobId: string, status: ApplicationStatus) =>
    request<JobStatusUpdateResponse>(`/api/v1/jobs/${jobId}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),

  deleteJob: (jobId: string) =>
    request<{ deleted_count: number }>(`/api/v1/jobs/${jobId}`, {
      method: "DELETE",
    }),

  deleteAllJobs: () =>
    request<{ deleted_count: number }>("/api/v1/jobs", {
      method: "DELETE",
    }),

  deleteHunt: (runId: string) =>
    request<{ deleted_count: number }>(`/api/v1/hunts/${runId}`, {
      method: "DELETE",
    }),

  deleteAllHunts: () =>
    request<{ deleted_count: number }>("/api/v1/hunts", {
      method: "DELETE",
    }),

  getProfile: () => request<ProfileConfigResponse>("/api/v1/profile"),

  updateProfile: (payload: ProfileUpdateRequest) =>
    request<ProfileUpdateResponse>("/api/v1/profile", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  getObservabilitySummary: () =>
    request<ObservabilitySummaryResponse>("/api/v1/observability/summary"),

  getTailoredResume: async (jobId: string): Promise<TailoredResumeResponse | null> => {
    const response = await fetch(`${API_BASE}/api/v1/jobs/${jobId}/resume`);
    if (response.status === 404) return null;
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    return (await response.json()) as TailoredResumeResponse;
  },

  generateTailoredResume: (
    jobId: string,
    options: { force_regenerate?: boolean; language?: "pt-BR" | "en-US" } = {}
  ) =>
    request<TailoredResumeResponse>(`/api/v1/jobs/${jobId}/resume`, {
      method: "POST",
      body: JSON.stringify({
        force_regenerate: options.force_regenerate ?? false,
        language: options.language ?? "pt-BR",
      }),
    }),
};
