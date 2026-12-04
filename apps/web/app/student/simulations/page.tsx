"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useSession } from "next-auth/react";
import { useEffect, useState } from "react";
import { PortalShell } from "../../../components/portal-shell";
import { CaseSummary, getCases } from "../../../lib/api";
import styles from "./page.module.css";

export default function SimulationListPage() {
  const { status } = useSession();
  const router = useRouter();
  const [cases, setCases] = useState<CaseSummary[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (status === "unauthenticated") {
      router.replace("/login");
      return;
    }
    if (status !== "authenticated") return;
    void getCases()
      .then(setCases)
      .catch((reason: unknown) => {
        setError(
          reason instanceof Error
            ? reason.message
            : "Patient cases could not be loaded.",
        );
      })
      .finally(() => setLoaded(true));
  }, [router, status]);

  if (status === "loading")
    return <main className={styles.state}>Loading your learning space…</main>;
  if (status === "unauthenticated")
    return <main className={styles.state}>Taking you to secure sign-in…</main>;
  return (
    <PortalShell role="Student" person="Clinical learning">
      <main className={styles.page}>
        <Link className={styles.back} href="/student">
          ← Back to dashboard
        </Link>
        <p className={styles.eyebrow}>PATIENT CASES</p>
        <h1>Choose a patient</h1>
        <p className={styles.lead}>
          Names are shown first. You will receive the clinical story only after
          opening a case.
        </p>
        <section className={styles.list} aria-label="Available patient cases">
          {cases.map((caseItem) => (
            <Link
              className={styles.patient}
              href={`/student/simulations/${encodeURIComponent(caseItem.id)}`}
              key={caseItem.id}
            >
              <span aria-hidden="true">
                {(caseItem.patient_name ?? "P").slice(0, 1)}
              </span>
              <strong>{caseItem.patient_name ?? "Patient record"}</strong>
              <small>Open patient record →</small>
            </Link>
          ))}
        </section>
        {!error && !loaded ? (
          <p className={styles.state}>Loading patient cases…</p>
        ) : null}
        {!error && loaded && cases.length === 0 ? (
          <p className={styles.state}>
            No patient cases have been published yet. Please ask your faculty
            reviewer to publish a case.
          </p>
        ) : null}
        {error ? (
          <p className={styles.error} role="alert">
            {error}
          </p>
        ) : null}
      </main>
    </PortalShell>
  );
}
