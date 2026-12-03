export interface CaseSummary {
  id: string;
  title: string;
  specialty: string;
  duration_minutes: number;
  patient_name?: string;
  patient_age?: string;
  patient_sex?: string;
  chief_complaint?: string;
  difficulty?: string;
  setting?: string;
}

export interface AttemptState {
  attempt_id: string;
  case: {
    id: string;
    title: string;
    duration_minutes: number;
  };
  patient?: Record<string, string>;
  conversation?: { speaker: "student" | "patient"; text: string; at: string }[];
  tests?: {
    id: string;
    label: string;
    result: string;
    interpretation: string;
    ordered: boolean;
  }[];
  treatment_options?: string[];
  difficulty?: string;
  setting?: string;
  assessment_feedback?: string;
  vitals: Record<string, string>;
  actions: { id: string; label: string }[];
  completed_actions: string[];
  timeline: {
    action: string;
    at: string;
    reasoning: string | null;
  }[];
  score: number;
  missed_critical_actions: string[];
  educational_use_only: boolean;
  status: "in_progress" | "completed" | "abandoned";
  message?: string;
}

const DEMO_TENANT_ID = process.env.NEXT_PUBLIC_DEMO_TENANT_ID;

function idempotencyKey(): string {
  return crypto.randomUUID();
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (DEMO_TENANT_ID) {
    headers.set("X-Tenant-ID", DEMO_TENANT_ID);
  }

  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      ...init,
      headers,
    });
  } catch {
    throw new Error(
      "Could not reach the simulation API. Check that it is running and try again.",
    );
  }

  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const detail =
      typeof payload === "object" &&
      payload !== null &&
      "detail" in payload &&
      typeof payload.detail === "string"
        ? payload.detail
        : `The simulation API returned an error (${response.status}).`;
    throw new Error(detail);
  }

  return payload as T;
}

export function getCases(): Promise<CaseSummary[]> {
  return request("/v1/cases");
}

export function startAttempt(caseId: string): Promise<AttemptState> {
  return request(`/v1/cases/${encodeURIComponent(caseId)}/attempts`, {
    method: "POST",
    headers: { "Idempotency-Key": idempotencyKey() },
  });
}

export function recordAction(
  attemptId: string,
  actionId: string,
  reasoning: string,
): Promise<AttemptState> {
  return request(`/v1/attempts/${encodeURIComponent(attemptId)}/actions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      action_id: actionId,
      reasoning: reasoning || null,
      idempotency_key: idempotencyKey(),
    }),
  });
}

export function completeAttempt(attemptId: string): Promise<AttemptState> {
  return request(`/v1/attempts/${encodeURIComponent(attemptId)}/complete`, {
    method: "POST",
  });
}

export function messagePatient(
  attemptId: string,
  message: string,
): Promise<AttemptState> {
  return request(`/v1/attempts/${encodeURIComponent(attemptId)}/messages`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
  });
}

export function orderTest(
  attemptId: string,
  testId: string,
): Promise<AttemptState> {
  return request(`/v1/attempts/${encodeURIComponent(attemptId)}/orders`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ test_id: testId }),
  });
}

export function submitAssessment(
  attemptId: string,
  diagnosis: string,
  plan: string,
): Promise<AttemptState> {
  return request(`/v1/attempts/${encodeURIComponent(attemptId)}/assessment`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ diagnosis, plan }),
  });
}
