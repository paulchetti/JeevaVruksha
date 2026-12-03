export interface AttemptSummary {
  id: string;
  case: {
    id: string;
    title: string;
    specialty: string | null;
    version: string;
  };
  status: string;
  score: number | null;
  started_at: string;
  completed_at: string | null;
}

export interface Member {
  user_id: string;
  email: string;
  display_name: string | null;
  user_status: string;
  role: string;
  membership_status: string;
  created_at: string;
}

export interface Invitation {
  id: string;
  email: string;
  role: string;
  state: string;
  expires_at: string;
  accepted_at: string | null;
  created_at: string;
  token?: string;
}

export interface ReportSummary {
  attempts_total: number;
  attempts_completed: number;
  attempts_in_progress: number;
  unique_learners: number;
  average_completed_score: number | null;
}

export interface CaseReport {
  case_id: string;
  title: string;
  specialty: string | null;
  attempts_total: number;
  attempts_completed: number;
  average_completed_score: number | null;
}

export interface CohortReport {
  cohort_id: string | null;
  cohort_name: string;
  attempts_total: number;
  attempts_completed: number;
  unique_learners: number;
  average_completed_score: number | null;
}

const demoTenantId = process.env.NEXT_PUBLIC_DEMO_TENANT_ID;

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (demoTenantId) headers.set("X-Tenant-ID", demoTenantId);
  if (init.body) headers.set("Content-Type", "application/json");
  let response: Response;
  try {
    response = await fetch(`/api${path}`, { ...init, headers });
  } catch {
    throw new Error("Could not reach the operations API.");
  }
  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const detail =
      typeof payload === "object" &&
      payload !== null &&
      "detail" in payload &&
      typeof payload.detail === "string"
        ? payload.detail
        : `The operations API returned an error (${response.status}).`;
    throw new Error(detail);
  }
  return payload as T;
}

export const getMyAttempts = () =>
  request<{ attempts: AttemptSummary[] }>("/v1/me/attempts");
export const getReportSummary = () =>
  request<ReportSummary>("/v1/reports/summary");
export const getCaseReport = () => request<CaseReport[]>("/v1/reports/cases");
export const getCohortReport = () =>
  request<CohortReport[]>("/v1/reports/cohorts");
export const getMembers = () => request<Member[]>("/v1/admin/members");
export const updateMember = (
  id: string,
  values: { role?: string; status?: string },
) =>
  request(`/v1/admin/members/${encodeURIComponent(id)}`, {
    method: "PATCH",
    body: JSON.stringify(values),
  });
export const getInvitations = () =>
  request<Invitation[]>("/v1/admin/invitations");
export const createInvitation = (values: {
  email: string;
  role: string;
  expires_in_hours: number;
}) =>
  request<Invitation>("/v1/admin/invitations", {
    method: "POST",
    body: JSON.stringify(values),
  });
export const revokeInvitation = (id: string) =>
  request<void>(`/v1/admin/invitations/${encodeURIComponent(id)}`, {
    method: "DELETE",
  });
