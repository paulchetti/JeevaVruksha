"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import {
  ClinicalCase,
  ProtocolPack,
  createClinicalCase,
  createProtocolPack,
  listClinicalCases,
  listProtocolPacks,
  publishClinicalCase,
  publishProtocolPack,
  submitClinicalCase,
  submitProtocolPack,
} from "../../lib/admin-api";
import styles from "./page.module.css";

const starterContent = JSON.stringify(
  {
    initial_vitals: {
      BP: "Not recordable",
      HR: "0",
      SpO2: "72%",
      Rhythm: "VF",
    },
    actions: {
      "start-cpr": {
        label: "Start high quality CPR",
        points: 30,
        critical: true,
      },
    },
  },
  null,
  2,
);

export default function AdministrationPage() {
  const [packs, setPacks] = useState<ProtocolPack[]>([]);
  const [cases, setCases] = useState<ClinicalCase[]>([]);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [nextPacks, nextCases] = await Promise.all([
        listProtocolPacks(),
        listClinicalCases(),
      ]);
      setPacks(nextPacks);
      setCases(nextCases);
    } catch (cause) {
      setError(
        cause instanceof Error
          ? cause.message
          : "Could not load administration data.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function run(action: () => Promise<unknown>, message: string) {
    setSaving(true);
    setError("");
    try {
      await action();
      setNotice(message);
      await load();
    } catch (cause) {
      setError(
        cause instanceof Error
          ? cause.message
          : "The operation could not be completed.",
      );
    } finally {
      setSaving(false);
    }
  }

  function createPack(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    void run(async () => {
      await createProtocolPack({
        version: String(data.get("version") ?? "").trim(),
        title: String(data.get("title") ?? "").trim(),
        jurisdiction_code: String(data.get("jurisdiction") ?? "IN").trim(),
      });
      event.currentTarget.reset();
    }, "Protocol pack saved as a draft.");
  }

  function createCase(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    let content: Record<string, unknown>;
    try {
      content = JSON.parse(String(data.get("content") ?? "")) as Record<
        string,
        unknown
      >;
    } catch {
      setError("Case content must be valid JSON.");
      return;
    }
    void run(async () => {
      await createClinicalCase({
        protocol_pack_id: String(data.get("protocolPack") ?? ""),
        slug: String(data.get("slug") ?? "").trim(),
        case_version: String(data.get("caseVersion") ?? "").trim(),
        title: String(data.get("caseTitle") ?? "").trim(),
        specialty: String(data.get("specialty") ?? "").trim(),
        duration_minutes: Number(data.get("duration")),
        content,
      });
      event.currentTarget.reset();
    }, "Clinical case saved as a draft.");
  }

  const editablePacks = packs.filter((pack) => pack.status !== "published");

  return (
    <main className={styles.page}>
      <header className={styles.header}>
        <div>
          <p className={styles.eyebrow}>DAIGNOSIM</p>
          <h1>Clinical content administration</h1>
          <p>Create, review, and publish versioned learning content.</p>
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

      <div className={styles.layout}>
        <section className={styles.panel} aria-labelledby="packs-heading">
          <h2 id="packs-heading">Protocol packs</h2>
          <form className={styles.form} onSubmit={createPack}>
            <label className={styles.field}>
              Version
              <input name="version" required placeholder="e.g. ACLS-2025.1" />
            </label>
            <label className={styles.field}>
              Title
              <input
                name="title"
                required
                placeholder="Local adult cardiac arrest protocol"
              />
            </label>
            <label className={styles.field}>
              Jurisdiction code
              <input name="jurisdiction" defaultValue="IN" required />
            </label>
            <button className={styles.button} disabled={saving} type="submit">
              Save protocol draft
            </button>
          </form>

          <h3>Existing protocol packs</h3>
          {loading ? (
            <p className={styles.empty}>Loading protocol packs…</p>
          ) : (
            <ul className={styles.records}>
              {packs.map((pack) => (
                <li className={styles.record} key={pack.id}>
                  <div className={styles.recordHeader}>
                    <strong>{pack.title}</strong>
                    <span>{pack.status.replace("_", " ")}</span>
                  </div>
                  <p className={styles.metadata}>
                    Version {pack.version} · Review: {pack.review_status}
                  </p>
                  <div className={styles.actions}>
                    {pack.status === "draft" && (
                      <button
                        className={styles.secondary}
                        disabled={saving}
                        onClick={() =>
                          void run(
                            () => submitProtocolPack(pack.id),
                            "Protocol pack submitted for review.",
                          )
                        }
                      >
                        Submit for review
                      </button>
                    )}
                    {pack.status === "in_review" && (
                      <button
                        className={styles.button}
                        disabled={saving}
                        onClick={() =>
                          void run(
                            () => publishProtocolPack(pack.id),
                            "Protocol pack published.",
                          )
                        }
                      >
                        Publish
                      </button>
                    )}
                  </div>
                </li>
              ))}
              {!packs.length && (
                <li className={styles.empty}>No protocol packs yet.</li>
              )}
            </ul>
          )}
        </section>

        <section className={styles.panel} aria-labelledby="cases-heading">
          <h2 id="cases-heading">Clinical cases</h2>
          <form className={styles.form} onSubmit={createCase}>
            <label className={styles.field}>
              Protocol pack
              <select name="protocolPack" required defaultValue="">
                <option disabled value="">
                  Choose a protocol pack
                </option>
                {editablePacks.map((pack) => (
                  <option key={pack.id} value={pack.id}>
                    {pack.title} ({pack.version})
                  </option>
                ))}
                {packs
                  .filter((pack) => pack.status === "published")
                  .map((pack) => (
                    <option key={pack.id} value={pack.id}>
                      {pack.title} ({pack.version})
                    </option>
                  ))}
              </select>
            </label>
            <label className={styles.field}>
              Slug
              <input name="slug" required placeholder="adult-cardiac-arrest" />
            </label>
            <label className={styles.field}>
              Case version
              <input name="caseVersion" required placeholder="v1" />
            </label>
            <label className={styles.field}>
              Title
              <input
                name="caseTitle"
                required
                placeholder="Adult cardiac arrest"
              />
            </label>
            <label className={styles.field}>
              Specialty
              <input
                name="specialty"
                required
                placeholder="Emergency medicine"
              />
            </label>
            <label className={styles.field}>
              Duration (minutes)
              <input min="1" name="duration" required type="number" />
            </label>
            <label className={styles.field}>
              Simulation content (JSON)
              <textarea defaultValue={starterContent} name="content" required />
            </label>
            <button
              className={styles.button}
              disabled={saving || !packs.length}
              type="submit"
            >
              Save case draft
            </button>
          </form>

          <h3>Existing cases</h3>
          {loading ? (
            <p className={styles.empty}>Loading clinical cases…</p>
          ) : (
            <ul className={styles.records}>
              {cases.map((clinicalCase) => (
                <li className={styles.record} key={clinicalCase.id}>
                  <div className={styles.recordHeader}>
                    <strong>{clinicalCase.title}</strong>
                    <span>{clinicalCase.status.replace("_", " ")}</span>
                  </div>
                  <p className={styles.metadata}>
                    {clinicalCase.specialty} · {clinicalCase.duration_minutes}{" "}
                    min · {clinicalCase.case_version}
                  </p>
                  <div className={styles.actions}>
                    {clinicalCase.status === "draft" && (
                      <button
                        className={styles.secondary}
                        disabled={saving}
                        onClick={() =>
                          void run(
                            () => submitClinicalCase(clinicalCase.id),
                            "Clinical case submitted for review.",
                          )
                        }
                      >
                        Submit for review
                      </button>
                    )}
                    {clinicalCase.status === "in_review" && (
                      <button
                        className={styles.button}
                        disabled={saving}
                        onClick={() =>
                          void run(
                            () => publishClinicalCase(clinicalCase.id),
                            "Clinical case published.",
                          )
                        }
                      >
                        Publish
                      </button>
                    )}
                  </div>
                </li>
              ))}
              {!cases.length && (
                <li className={styles.empty}>No clinical cases yet.</li>
              )}
            </ul>
          )}
        </section>
      </div>
    </main>
  );
}
