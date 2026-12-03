import Link from "next/link";
import { Metric, PortalShell } from "../../components/portal-shell";
import styles from "../student/page.module.css";

export default function FacultyDashboard() {
  return (
    <PortalShell role="Faculty" person="Dr. Priya Menon · Emergency Medicine">
      <section className={styles.page}>
        <p className={styles.eyebrow}>TEACHING OVERVIEW</p>
        <h1>See where your learners need support.</h1>
        <p className={styles.lead}>
          Use performance signals to guide debriefs, then publish case material
          for focused practice.
        </p>
        <div className={styles.metrics}>
          <Metric
            label="Active learners"
            value="84"
            note="Across three assigned groups"
          />
          <Metric
            label="Completion this week"
            value="76%"
            note="Up 8% from last week"
          />
          <Metric
            label="Safety actions missed"
            value="9"
            note="Review escalation decisions"
          />
        </div>
        <section className={styles.split}>
          <article className={styles.feature}>
            <p className={styles.eyebrow}>TEACHING SIGNAL</p>
            <h2>Early escalation is the main gap.</h2>
            <p>
              In the respiratory deterioration case, 28% of learners delayed
              escalation after recognising a red flag.
            </p>
            <div className={styles.tags}>
              <span>Respiratory cohort</span>
              <span>24 learners</span>
            </div>
            <Link href="/operations">Open performance report</Link>
          </article>
          <aside className={styles.plan}>
            <p className={styles.eyebrow}>CONTENT STUDIO</p>
            <h2>Shape the next practice case</h2>
            <ol>
              <li>
                <b>Draft</b>
                <span>Create a structured patient scenario</span>
              </li>
              <li>
                <b>Review</b>
                <span>Send content for clinical approval</span>
              </li>
              <li>
                <b>Publish</b>
                <span>Assign approved cases to learners</span>
              </li>
            </ol>
            <Link href="/admin">Open case authoring</Link>
          </aside>
        </section>
        <section className={styles.activity}>
          <div>
            <p className={styles.eyebrow}>NEXT DEBRIEF</p>
            <h2>Year 3 emergency group</h2>
          </div>
          <article>
            <b>Thursday · 2:30 PM</b>
            <span>
              Use the cohort report to focus the discussion on ABCDE
              prioritisation.
            </span>
            <Link href="/operations">Review cohort report</Link>
          </article>
        </section>
      </section>
    </PortalShell>
  );
}
