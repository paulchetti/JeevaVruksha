"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useSession } from "next-auth/react";
import { useEffect, useState } from "react";
import { Metric, PortalShell } from "../../components/portal-shell";
import styles from "./page.module.css";

export default function StudentDashboard() {
  const { status } = useSession();
  const router = useRouter();
  const [profile, setProfile] = useState({
    name: "Student",
    className: "MBBS learner",
  });
  useEffect(() => {
    if (status === "unauthenticated") {
      router.replace("/login");
      return;
    }
    if (status !== "authenticated") return;
    void fetch("/api/v1/me", { cache: "no-store" })
      .then((response) => (response.ok ? response.json() : null))
      .then(
        (
          person: { name?: string | null; class_name?: string | null } | null,
        ) => {
          if (person)
            setProfile({
              name: person.name ?? "Student",
              className: person.class_name ?? "MBBS learner",
            });
        },
      );
  }, [router, status]);
  const firstName = profile.name.split(" ")[0] || "Student";
  if (status === "loading") {
    return <main className={styles.loading}>Loading your learning space…</main>;
  }
  if (status === "unauthenticated") {
    return (
      <main className={styles.loading}>Taking you to secure sign-in…</main>
    );
  }

  return (
    <PortalShell
      role="Student"
      person={`${profile.name} · ${profile.className}`}
    >
      <section id="overview" className={styles.page}>
        <p className={styles.eyebrow}>YOUR LEARNING SPACE</p>
        <h1>Good afternoon, {firstName}.</h1>
        <p className={styles.lead}>
          Continue building safe clinical judgement through deliberate practice.
        </p>
        <div className={styles.metrics}>
          <Metric
            label="Practice streak"
            value="4 days"
            note="Keep the momentum going"
          />
          <Metric label="Cases completed" value="12" note="3 this month" />
          <Metric
            label="Reflection score"
            value="82%"
            note="Above your cohort average"
          />
        </div>
        <section id="work" className={styles.split}>
          <article className={styles.feature}>
            <p className={styles.eyebrow}>GUIDED PRACTICE</p>
            <h2>Start a patient case</h2>
            <p>
              Read the patient story, capture your findings, request only the
              investigations you need, then record your clinical impression.
            </p>
            <div className={styles.tags}>
              <span>Step by step</span>
              <span>Work at your own pace</span>
              <span>Education only</span>
            </div>
            <Link href="/student/simulations">Begin simulation</Link>
          </article>
          <aside className={styles.plan}>
            <p className={styles.eyebrow}>THIS WEEK</p>
            <h2>Your practice plan</h2>
            <ol>
              <li>
                <b>Today</b>
                <span>Complete respiratory case</span>
              </li>
              <li>
                <b>Thu</b>
                <span>Review feedback and notes</span>
              </li>
              <li>
                <b>Fri</b>
                <span>Try an emergency case</span>
              </li>
            </ol>
          </aside>
        </section>
        <section id="activity" className={styles.activity}>
          <div>
            <p className={styles.eyebrow}>RECENT ACTIVITY</p>
            <h2>Keep reflecting, not just completing.</h2>
          </div>
          <article>
            <b>Abdominal pain assessment</b>
            <span>Completed yesterday · Score 86%</span>
            <Link href="/operations">View learning record</Link>
          </article>
        </section>
      </section>
    </PortalShell>
  );
}
