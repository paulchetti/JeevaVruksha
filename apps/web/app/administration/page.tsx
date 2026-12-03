import Link from "next/link";
import { Metric, PortalShell } from "../../components/portal-shell";
import styles from "../student/page.module.css";

export default function AdministrationDashboard() {
  return (
    <PortalShell role="Administration" person="College Administration">
      <section className={styles.page}>
        <p className={styles.eyebrow}>INSTITUTION CONTROL CENTRE</p>
        <h1>Keep learner access accurate and secure.</h1>
        <p className={styles.lead}>
          Manage student and staff records, institution membership, and access
          to DaignoSim.
        </p>
        <div className={styles.metrics}>
          <Metric
            label="Active students"
            value="386"
            note="18 awaiting first sign-in"
          />
          <Metric
            label="Faculty accounts"
            value="27"
            note="All accounts active"
          />
          <Metric
            label="Pending invitations"
            value="5"
            note="Expire in the next 7 days"
          />
        </div>
        <section className={styles.split}>
          <article className={styles.feature}>
            <p className={styles.eyebrow}>STUDENT RECORDS</p>
            <h2>Manage college access in one place.</h2>
            <p>
              Add students with their college ID, class, contact information and
              city. Suspend or remove departed students without affecting
              clinical learning records.
            </p>
            <div className={styles.tags}>
              <span>Roll number</span>
              <span>Class</span>
              <span>Contact details</span>
            </div>
            <Link href="/operations">Open people & access</Link>
          </article>
          <aside className={styles.plan}>
            <p className={styles.eyebrow}>ONBOARDING</p>
            <h2>Simple, secure first access</h2>
            <ol>
              <li>
                <b>1</b>
                <span>Admin creates a student or staff account</span>
              </li>
              <li>
                <b>2</b>
                <span>User receives a temporary college credential</span>
              </li>
              <li>
                <b>3</b>
                <span>User sets a private password at first sign-in</span>
              </li>
            </ol>
          </aside>
        </section>
        <section className={styles.activity}>
          <div>
            <p className={styles.eyebrow}>ADMINISTRATION TASKS</p>
            <h2>What needs attention</h2>
          </div>
          <article>
            <b>18 student accounts await activation</b>
            <span>
              Confirm the latest roll-number list before the next teaching
              block.
            </span>
            <Link href="/operations">Review access records</Link>
          </article>
        </section>
      </section>
    </PortalShell>
  );
}
