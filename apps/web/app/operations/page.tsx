"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import {
  AttemptSummary,
  CaseReport,
  CohortReport,
  getCaseReport,
  getCohortReport,
  getInvitations,
  getMembers,
  getMyAttempts,
  getReportSummary,
  Invitation,
  Member,
  ReportSummary,
  createInvitation,
  revokeInvitation,
  updateMember,
} from "../../lib/operations-api";
import styles from "./page.module.css";

type Tab = "history" | "reports" | "people";
const roles = [
  "student",
  "faculty",
  "college_admin",
  "clinical_content_reviewer",
];
const date = (value: string | null) =>
  value ? new Date(value).toLocaleString() : "—";
const score = (value: number | null) => (value === null ? "—" : `${value}%`);

export default function OperationsPage() {
  const [tab, setTab] = useState<Tab>("history");
  const [attempts, setAttempts] = useState<AttemptSummary[]>([]);
  const [summary, setSummary] = useState<ReportSummary | null>(null);
  const [cases, setCases] = useState<CaseReport[]>([]);
  const [cohorts, setCohorts] = useState<CohortReport[]>([]);
  const [members, setMembers] = useState<Member[]>([]);
  const [invitations, setInvitations] = useState<Invitation[]>([]);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const my = await getMyAttempts();
      setAttempts(my.attempts);
      const [report, caseData, cohortData, memberData, invitationData] =
        await Promise.allSettled([
          getReportSummary(),
          getCaseReport(),
          getCohortReport(),
          getMembers(),
          getInvitations(),
        ]);
      if (report.status === "fulfilled") setSummary(report.value);
      if (caseData.status === "fulfilled") setCases(caseData.value);
      if (cohortData.status === "fulfilled") setCohorts(cohortData.value);
      if (memberData.status === "fulfilled") setMembers(memberData.value);
      if (invitationData.status === "fulfilled")
        setInvitations(invitationData.value);
    } catch (cause) {
      setError(
        cause instanceof Error
          ? cause.message
          : "Could not load operations data.",
      );
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => {
    void load();
  }, [load]);
  async function action(work: () => Promise<unknown>, message: string) {
    setError("");
    try {
      await work();
      setNotice(message);
      await load();
    } catch (cause) {
      setError(
        cause instanceof Error
          ? cause.message
          : "The operation could not be completed.",
      );
    }
  }
  function invite(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    void action(async () => {
      const item = await createInvitation({
        email: String(data.get("email")),
        role: String(data.get("role")),
        expires_in_hours: Number(data.get("expiry")),
      });
      setNotice(
        `Invitation created. Share this one-time token securely: ${item.token ?? ""}`,
      );
      event.currentTarget.reset();
    }, "Invitation created.");
  }
  return (
    <main className={styles.page}>
      <header className={styles.header}>
        <div>
          <p className={styles.eyebrow}>DAIGNOSIM OPERATIONS</p>
          <h1>Learning operations</h1>
          <p>Review your work, cohort performance, and institutional access.</p>
        </div>
        <Link className={styles.back} href="/">
          Learner simulations
        </Link>
      </header>
      {notice && (
        <p className={styles.notice} role="status">
          {notice}
        </p>
      )}
      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}
      <nav className={styles.tabs} aria-label="Operations sections">
        {(["history", "reports", "people"] as Tab[]).map((item) => (
          <button
            key={item}
            className={tab === item ? styles.active : ""}
            onClick={() => setTab(item)}
          >
            {item === "history"
              ? "My attempts"
              : item === "reports"
                ? "Faculty reports"
                : "People & invitations"}
          </button>
        ))}
      </nav>
      {loading ? (
        <p>Loading operations data…</p>
      ) : (
        <>
          {tab === "history" && <History attempts={attempts} />}
          {tab === "reports" && (
            <Reports summary={summary} cases={cases} cohorts={cohorts} />
          )}
          {tab === "people" && (
            <People
              members={members}
              invitations={invitations}
              onInvite={invite}
              onUpdate={(id, values) =>
                action(() => updateMember(id, values), "Membership updated.")
              }
              onRevoke={(id) =>
                action(() => revokeInvitation(id), "Invitation revoked.")
              }
            />
          )}
        </>
      )}
    </main>
  );
}
function History({ attempts }: { attempts: AttemptSummary[] }) {
  return (
    <section className={styles.panel}>
      <h2>My simulation attempts</h2>
      <table>
        <thead>
          <tr>
            <th>Case</th>
            <th>Status</th>
            <th>Score</th>
            <th>Started</th>
            <th>Completed</th>
          </tr>
        </thead>
        <tbody>
          {attempts.map((item) => (
            <tr key={item.id}>
              <td>
                {item.case.title}
                <br />
                <small>{item.case.specialty}</small>
              </td>
              <td>{item.status}</td>
              <td>{score(item.score)}</td>
              <td>{date(item.started_at)}</td>
              <td>{date(item.completed_at)}</td>
            </tr>
          ))}
          {!attempts.length && (
            <tr>
              <td colSpan={5}>No saved attempts yet.</td>
            </tr>
          )}
        </tbody>
      </table>
    </section>
  );
}
function Reports({
  summary,
  cases,
  cohorts,
}: {
  summary: ReportSummary | null;
  cases: CaseReport[];
  cohorts: CohortReport[];
}) {
  return (
    <>
      <section className={styles.grid}>
        {[
          ["Attempts", summary?.attempts_total],
          ["Completed", summary?.attempts_completed],
          ["In progress", summary?.attempts_in_progress],
          ["Learners", summary?.unique_learners],
          ["Average score", score(summary?.average_completed_score ?? null)],
        ].map(([label, value]) => (
          <div className={styles.card} key={String(label)}>
            <p className={styles.label}>{label}</p>
            <p className={styles.metric}>{value}</p>
          </div>
        ))}
      </section>
      <ReportTable title="Performance by case" rows={cases} />
      <ReportTable title="Performance by cohort" rows={cohorts} />
    </>
  );
}
function ReportTable({
  title,
  rows,
}: {
  title: string;
  rows: (CaseReport | CohortReport)[];
}) {
  return (
    <section className={styles.panel}>
      <h2>{title}</h2>
      <table>
        <thead>
          <tr>
            <th>Group</th>
            <th>Attempts</th>
            <th>Completed</th>
            <th>Learners</th>
            <th>Average score</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((item) => (
            <tr
              key={
                "case_id" in item
                  ? item.case_id
                  : (item.cohort_id ?? "unassigned")
              }
            >
              <td>{"title" in item ? item.title : item.cohort_name}</td>
              <td>{item.attempts_total}</td>
              <td>{item.attempts_completed}</td>
              <td>{"unique_learners" in item ? item.unique_learners : "—"}</td>
              <td>{score(item.average_completed_score)}</td>
            </tr>
          ))}
          {!rows.length && (
            <tr>
              <td colSpan={5}>No report data yet.</td>
            </tr>
          )}
        </tbody>
      </table>
    </section>
  );
}
function People({
  members,
  invitations,
  onInvite,
  onUpdate,
  onRevoke,
}: {
  members: Member[];
  invitations: Invitation[];
  onInvite: (event: FormEvent<HTMLFormElement>) => void;
  onUpdate: (id: string, values: { role?: string; status?: string }) => void;
  onRevoke: (id: string) => void;
}) {
  return (
    <>
      <section className={styles.panel}>
        <h2>Invite a colleague</h2>
        <form onSubmit={onInvite}>
          <input
            name="email"
            type="email"
            required
            placeholder="colleague@institution.edu"
          />
          <select name="role" defaultValue="student">
            {roles.map((role) => (
              <option key={role}>{role}</option>
            ))}
          </select>
          <select name="expiry" defaultValue="168">
            <option value="24">24 hours</option>
            <option value="168">7 days</option>
            <option value="720">30 days</option>
          </select>
          <button className={styles.button}>Create invitation</button>
        </form>
      </section>
      <section className={styles.panel}>
        <h2>Members</h2>
        <table>
          <thead>
            <tr>
              <th>Person</th>
              <th>Role</th>
              <th>Access</th>
              <th>Update</th>
            </tr>
          </thead>
          <tbody>
            {members.map((member) => (
              <tr key={member.user_id}>
                <td>
                  {member.display_name ?? member.email}
                  <br />
                  <small>{member.email}</small>
                </td>
                <td>
                  <select
                    defaultValue={member.role}
                    onChange={(event) =>
                      onUpdate(member.user_id, { role: event.target.value })
                    }
                  >
                    {roles.map((role) => (
                      <option key={role}>{role}</option>
                    ))}
                  </select>
                </td>
                <td>
                  <select
                    defaultValue={member.membership_status}
                    onChange={(event) =>
                      onUpdate(member.user_id, { status: event.target.value })
                    }
                  >
                    <option value="active">active</option>
                    <option value="suspended">suspended</option>
                    <option value="revoked">revoked</option>
                  </select>
                </td>
                <td>{member.user_status}</td>
              </tr>
            ))}
            {!members.length && (
              <tr>
                <td colSpan={4}>No members found.</td>
              </tr>
            )}
          </tbody>
        </table>
      </section>
      <section className={styles.panel}>
        <h2>Invitations</h2>
        <table>
          <thead>
            <tr>
              <th>Email</th>
              <th>Role</th>
              <th>Status</th>
              <th>Expires</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {invitations.map((item) => (
              <tr key={item.id}>
                <td>{item.email}</td>
                <td>{item.role}</td>
                <td>{item.state}</td>
                <td>{date(item.expires_at)}</td>
                <td>
                  {item.state === "pending" && (
                    <button
                      className={styles.secondary}
                      onClick={() => onRevoke(item.id)}
                    >
                      Revoke
                    </button>
                  )}
                </td>
              </tr>
            ))}
            {!invitations.length && (
              <tr>
                <td colSpan={5}>No invitations found.</td>
              </tr>
            )}
          </tbody>
        </table>
      </section>
    </>
  );
}
