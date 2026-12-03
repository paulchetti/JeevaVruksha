export interface ProtocolPack {
  id: string;
  version: string;
  title: string;
  status: "draft" | "in_review" | "published" | "retired";
  review_status: string;
  effective_date: string | null;
}

export interface ClinicalCase {
  id: string;
  protocol_pack_id: string;
  slug: string;
  case_version: string;
  title: string;
  specialty: string;
  duration_minutes: number;
  status: "draft" | "in_review" | "published" | "retired";
  review_status: string;
  effective_date: string | null;
}

export interface ProtocolPackInput {
  version: string;
  title: string;
  jurisdiction_code: string;
}

export interface ClinicalCaseInput {
  protocol_pack_id: string;
  slug: string;
  case_version: string;
  title: string;
  specialty: string;
  duration_minutes: number;
  content: Record<string, unknown>;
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
    throw new Error("Could not reach the administration API.");
  }
  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const detail =
      typeof payload === "object" &&
      payload !== null &&
      "detail" in payload &&
      typeof payload.detail === "string"
        ? payload.detail
        : `The administration API returned an error (${response.status}).`;
    throw new Error(detail);
  }
  return payload as T;
}

export const listProtocolPacks = () =>
  request<ProtocolPack[]>("/v1/admin/protocol-packs");
export const listClinicalCases = () =>
  request<ClinicalCase[]>("/v1/admin/cases");

export const createProtocolPack = (input: ProtocolPackInput) =>
  request<ProtocolPack>("/v1/admin/protocol-packs", {
    method: "POST",
    body: JSON.stringify(input),
  });

export const createClinicalCase = (input: ClinicalCaseInput) =>
  request<ClinicalCase>("/v1/admin/cases", {
    method: "POST",
    body: JSON.stringify(input),
  });

export const submitProtocolPack = (id: string) =>
  request<ProtocolPack>(
    `/v1/admin/protocol-packs/${encodeURIComponent(id)}/submit-review`,
    {
      method: "POST",
    },
  );

export const publishProtocolPack = (id: string) =>
  request<ProtocolPack>(
    `/v1/admin/protocol-packs/${encodeURIComponent(id)}/publish`,
    {
      method: "POST",
    },
  );

export const submitClinicalCase = (id: string) =>
  request<ClinicalCase>(
    `/v1/admin/cases/${encodeURIComponent(id)}/submit-review`,
    {
      method: "POST",
    },
  );

export const publishClinicalCase = (id: string) =>
  request<ClinicalCase>(`/v1/admin/cases/${encodeURIComponent(id)}/publish`, {
    method: "POST",
  });
