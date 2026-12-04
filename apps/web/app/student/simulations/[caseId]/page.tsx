"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useSession } from "next-auth/react";
import { useEffect, useMemo, useState } from "react";
import { PortalShell } from "../../../../components/portal-shell";
import {
  AttemptState,
  orderTest,
  startAttempt,
  submitAssessment,
} from "../../../../lib/api";
import styles from "./page.module.css";

const STEPS = [
  "Read the story",
  "Record findings",
  "Request tests",
  "Interpret results",
  "Diagnosis",
  "Treatment",
];

export default function PatientSimulationPage() {
  const { status } = useSession();
  const router = useRouter();
  const params = useParams<{ caseId: string }>();
  const [attempt, setAttempt] = useState<AttemptState | null>(null);
  const [step, setStep] = useState(0);
  const [observations, setObservations] = useState("");
  const [workingDiagnosis, setWorkingDiagnosis] = useState("");
  const [finalDiagnosis, setFinalDiagnosis] = useState("");
  const [reasoning, setReasoning] = useState("");
  const [treatment, setTreatment] = useState("");
  const [selectedTests, setSelectedTests] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (status === "unauthenticated") {
      router.replace("/login");
      return;
    }
    if (status !== "authenticated" || !params.caseId) return;
    void startAttempt(params.caseId)
      .then(setAttempt)
      .catch((reason: unknown) =>
        setError(
          reason instanceof Error
            ? reason.message
            : "The patient record could not be opened.",
        ),
      );
  }, [params.caseId, router, status]);

  const orderedTests = useMemo(
    () => attempt?.tests?.filter((test) => test.ordered) ?? [],
    [attempt],
  );
  if (status === "loading")
    return <main className={styles.loading}>Loading your learning space…</main>;
  if (status === "unauthenticated")
    return (
      <main className={styles.loading}>Taking you to secure sign-in…</main>
    );
  if (error)
    return (
      <PortalShell role="Student" person="Clinical learning">
        <p className={styles.error} role="alert">
          {error}
        </p>
      </PortalShell>
    );
  if (!attempt)
    return (
      <PortalShell role="Student" person="Clinical learning">
        <p className={styles.loading}>Opening patient record…</p>
      </PortalShell>
    );

  const patient = attempt.patient ?? {};
  const hasTests = selectedTests.length > 0 || orderedTests.length > 0;
  const goNext = () =>
    setStep((current) => Math.min(current + 1, STEPS.length - 1));
  async function requestTests() {
    if (!selectedTests.length || !attempt) return;
    setBusy(true);
    setError("");
    try {
      let latest: AttemptState = attempt;
      for (const testId of selectedTests)
        latest = await orderTest(latest.attempt_id, testId);
      setAttempt(latest);
      setStep(3);
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "The selected investigations could not be requested.",
      );
    } finally {
      setBusy(false);
    }
  }
  async function finishAssessment() {
    if (!finalDiagnosis.trim() || !attempt) return;
    setBusy(true);
    setError("");
    try {
      setAttempt(
        await submitAssessment(
          attempt.attempt_id,
          finalDiagnosis,
          `Observed findings: ${observations}\nWorking diagnosis: ${workingDiagnosis}\nReasoning: ${reasoning}\nTreatment plan: ${treatment}`,
        ),
      );
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Your assessment could not be submitted.",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <PortalShell role="Student" person="Clinical learning">
      <main className={styles.page}>
        <Link className={styles.back} href="/student/simulations">
          ← Patient list
        </Link>
        <header className={styles.header}>
          <div>
            <p className={styles.eyebrow}>GUIDED CLINICAL REASONING</p>
            <h1>{patient.name ?? "Patient record"}</h1>
            <p>There is no timer. Move forward when you are ready.</p>
          </div>
          <span>Education only</span>
        </header>
        <ol
          className={styles.steps}
          style={{ gridTemplateColumns: "repeat(6, minmax(0, 1fr))" }}
        >
          {STEPS.map((label, index) => (
            <li
              className={
                index === step
                  ? styles.current
                  : index < step
                    ? styles.done
                    : ""
              }
              key={label}
            >
              <button
                type="button"
                onClick={() => index <= step && setStep(index)}
                disabled={index > step}
              >
                <b>{index + 1}</b>
                {label}
              </button>
            </li>
          ))}
        </ol>
        <section className={styles.card}>
          {step === 0 ? (
            <>
              <p className={styles.eyebrow}>STEP 1 OF 6</p>
              <h2>Patient story</h2>
              <div className={styles.story}>
                {(
                  patient.story ??
                  patient.opening ??
                  "The patient story is being prepared by the clinical reviewer."
                )
                  .split("\n")
                  .map((paragraph) => (
                    <p key={paragraph}>{paragraph}</p>
                  ))}
              </div>
              <p className={styles.prompt}>
                As you read, note the symptoms, their duration, medicines
                already used, and possible contributing factors.
              </p>
              <button className={styles.primary} type="button" onClick={goNext}>
                Record my observations
              </button>
            </>
          ) : null}
          {step === 1 ? (
            <>
              <p className={styles.eyebrow}>STEP 2 OF 6</p>
              <h2>What did you observe?</h2>
              <label>
                Symptoms and clinically relevant findings
                <textarea
                  value={observations}
                  onChange={(event) => setObservations(event.target.value)}
                  placeholder="Write the symptoms, duration, medications, relevant history and possible contributing factors you observed."
                />
              </label>
              <label>
                Initial working diagnosis (optional)
                <input
                  value={workingDiagnosis}
                  onChange={(event) => setWorkingDiagnosis(event.target.value)}
                  placeholder="Your current clinical impression"
                />
              </label>
              <button
                className={styles.primary}
                type="button"
                onClick={goNext}
                disabled={!observations.trim()}
              >
                Continue to investigations
              </button>
            </>
          ) : null}
          {step === 2 ? (
            <>
              <p className={styles.eyebrow}>STEP 3 OF 6</p>
              <h2>Request investigations</h2>
              <p className={styles.copy}>
                Select the investigations you consider useful. Results appear
                only after you request them.
              </p>
              <fieldset>
                <legend>Available investigations</legend>
                <div className={styles.tests}>
                  {(attempt.tests ?? []).map((test) => (
                    <label className={styles.test} key={test.id}>
                      <input
                        type="checkbox"
                        checked={
                          selectedTests.includes(test.id) || test.ordered
                        }
                        disabled={test.ordered}
                        onChange={() =>
                          setSelectedTests((current) =>
                            current.includes(test.id)
                              ? current.filter((id) => id !== test.id)
                              : [...current, test.id],
                          )
                        }
                      />
                      <span>{test.label}</span>
                      {test.ordered ? <small>Already requested</small> : null}
                    </label>
                  ))}
                </div>
              </fieldset>
              <button
                className={styles.primary}
                type="button"
                onClick={() => void requestTests()}
                disabled={!selectedTests.length || busy}
              >
                {busy ? "Requesting…" : "Request selected tests"}
              </button>
            </>
          ) : null}
          {step === 3 ? (
            <>
              <p className={styles.eyebrow}>STEP 4 OF 6</p>
              <h2>Review the reports</h2>
              {orderedTests.length ? (
                <div className={styles.results} aria-live="polite">
                  {orderedTests.map((test) => (
                    <article key={test.id}>
                      <h3>{test.label}</h3>
                      <p>
                        <b>Report:</b> {test.result}
                      </p>
                      <p>{test.interpretation}</p>
                    </article>
                  ))}
                </div>
              ) : (
                <p className={styles.notice}>
                  No reports are available yet. Return to investigations to
                  request one or more tests.
                </p>
              )}
              <button
                className={styles.primary}
                type="button"
                onClick={goNext}
                disabled={!hasTests}
              >
                Form my diagnosis
              </button>
            </>
          ) : null}
          {step === 4 ? (
            <>
              <p className={styles.eyebrow}>STEP 5 OF 6</p>
              <h2>Clinical impression</h2>
              <label>
                Final diagnosis or differential diagnosis
                <textarea
                  value={finalDiagnosis}
                  onChange={(event) => setFinalDiagnosis(event.target.value)}
                  placeholder="State your diagnosis and, where appropriate, alternative diagnoses."
                />
              </label>
              <label>
                Why does the evidence support it?
                <textarea
                  value={reasoning}
                  onChange={(event) => setReasoning(event.target.value)}
                  placeholder="Connect the story, observations and report findings."
                />
              </label>
              <button
                className={styles.primary}
                type="button"
                onClick={goNext}
                disabled={!finalDiagnosis.trim()}
              >
                Continue to treatment
              </button>
              {attempt.assessment_feedback ? (
                <aside className={styles.feedback}>
                  <b>Learning feedback</b>
                  <p>{attempt.assessment_feedback}</p>
                </aside>
              ) : null}
            </>
          ) : null}
          {step === 5 ? (
            <>
              <p className={styles.eyebrow}>STEP 6 OF 6</p>
              <h2>Treatment and management plan</h2>
              <p className={styles.copy}>
                Record the management approach you would discuss with a
                supervising clinician. This is a learning exercise, not
                patient-specific medical advice.
              </p>
              {attempt.treatment_options?.length ? (
                <div
                  className={styles.options}
                  aria-label="Treatment planning prompts"
                  style={{
                    display: "flex",
                    flexWrap: "wrap",
                    gap: "8px",
                    margin: "18px 0",
                  }}
                >
                  {attempt.treatment_options.map((option) => (
                    <button
                      key={option}
                      type="button"
                      style={{
                        background: "#f3f8f5",
                        border: "1px solid #bcd7cb",
                        borderRadius: "999px",
                        color: "#225b43",
                        cursor: "pointer",
                        fontWeight: 700,
                        padding: "9px 11px",
                      }}
                      onClick={() =>
                        setTreatment((current) =>
                          current ? `${current}\n${option}` : option,
                        )
                      }
                    >
                      {option}
                    </button>
                  ))}
                </div>
              ) : null}
              <label>
                Treatment, follow-up and safety-netting plan
                <textarea
                  value={treatment}
                  onChange={(event) => setTreatment(event.target.value)}
                  placeholder="Describe appropriate treatment, lifestyle advice, monitoring, referral or follow-up, and safety-netting."
                />
              </label>
              <button
                className={styles.primary}
                type="button"
                onClick={() => void finishAssessment()}
                disabled={!treatment.trim() || busy}
              >
                {busy
                  ? "Submitting…"
                  : "Submit clinical impression and treatment plan"}
              </button>
              {attempt.assessment_feedback ? (
                <aside className={styles.feedback}>
                  <b>Learning feedback</b>
                  <p>{attempt.assessment_feedback}</p>
                </aside>
              ) : null}
            </>
          ) : null}
        </section>
        {error ? (
          <p className={styles.error} role="alert">
            {error}
          </p>
        ) : null}
      </main>
    </PortalShell>
  );
}
