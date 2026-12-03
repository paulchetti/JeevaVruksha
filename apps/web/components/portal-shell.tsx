"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { signOut } from "next-auth/react";
import styles from "./portal-shell.module.css";

export function PortalShell({
  role,
  person,
  children,
}: {
  role: string;
  person: string;
  children: ReactNode;
}) {
  return (
    <main className={styles.shell}>
      <aside className={styles.rail}>
        <Link className={styles.brand} href="/">
          <b>DS</b>
          <span>DaignoSim</span>
        </Link>
        <p className={styles.role}>{role} PORTAL</p>
        <nav>
          <a className={styles.active} href="#overview">
            Overview
          </a>
          <a href="#work">My work</a>
          <a href="#activity">Activity</a>
        </nav>
        <div className={styles.railFoot}>
          <small>EDUCATION ONLY</small>
          <p>Clinical practice without patient risk.</p>
        </div>
      </aside>
      <section className={styles.content}>
        <header className={styles.topbar}>
          <Link href="/">Public site</Link>
          <div>
            <span className={styles.dot} /> {person}
            <button
              onClick={() => void signOut({ callbackUrl: "/" })}
              style={{
                marginLeft: "1rem",
                border: "1px solid #79a99b",
                borderRadius: "7px",
                background: "transparent",
                color: "#174d42",
                cursor: "pointer",
                font: "inherit",
                fontWeight: 700,
                padding: "8px 12px",
              }}
              type="button"
            >
              Log out
            </button>
          </div>
        </header>
        {children}
      </section>
    </main>
  );
}

export function Metric({
  label,
  value,
  note,
}: {
  label: string;
  value: string;
  note: string;
}) {
  return (
    <article className={styles.metric}>
      <p>{label}</p>
      <strong>{value}</strong>
      <span>{note}</span>
    </article>
  );
}
