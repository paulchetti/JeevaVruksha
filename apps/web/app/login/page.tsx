"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { signIn } from "next-auth/react";
import { useRouter } from "next/navigation";
import styles from "./page.module.css";

type Role = "student" | "faculty" | "administration";
const roles: { id: Role; title: string; copy: string }[] = [
  {
    id: "student",
    title: "Student",
    copy: "Practise cases and review your progress.",
  },
  {
    id: "faculty",
    title: "Faculty",
    copy: "Guide learners and publish clinical cases.",
  },
  {
    id: "administration",
    title: "Administration",
    copy: "Manage college people, roles and access.",
  },
];

export default function LoginPage() {
  const [role, setRole] = useState<Role>("student");
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [college, setCollege] = useState(
    process.env.NEXT_PUBLIC_COLLEGE_SLUG ?? "",
  );
  const [message, setMessage] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const router = useRouter();
  const oidcEnabled = process.env.NEXT_PUBLIC_OIDC_ENABLED === "true";
  const selected = roles.find((item) => item.id === role)!;
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!college.trim() || !identifier.trim() || !password.trim()) {
      setMessage("Enter your college code, ID, and password to continue.");
      return;
    }
    setSubmitting(true);
    setMessage("");
    const result = await signIn("college-credentials", {
      college,
      username: identifier,
      password,
      redirect: false,
    });
    setSubmitting(false);
    if (!result?.ok) {
      setMessage("We could not verify those college credentials.");
      return;
    }
    router.push(role === "administration" ? "/administration" : `/${role}`);
  }
  return (
    <main className={styles.page}>
      <section className={styles.intro}>
        <Link className={styles.brand} href="/">
          <b>DS</b>
          <span>
            DaignoSim<small>Clinical learning environment</small>
          </span>
        </Link>
        <div>
          <p className={styles.eyebrow}>INSTITUTIONAL ACCESS</p>
          <h1>Learning that is safe, structured, and personal.</h1>
          <p>
            One protected learning space for students, faculty, and college
            administration.
          </p>
        </div>
        <p className={styles.footer}>
          DaignoSim is an education and simulation platform. It is never for
          real patient care.
        </p>
      </section>
      <section className={styles.formSide}>
        <div className={styles.card}>
          <Link href="/" className={styles.back}>
            Return to home
          </Link>
          <p className={styles.eyebrow}>WELCOME BACK</p>
          <h2>Choose your workspace</h2>
          <div className={styles.roles}>
            {roles.map((item) => (
              <button
                key={item.id}
                type="button"
                className={role === item.id ? styles.selected : ""}
                onClick={() => {
                  setRole(item.id);
                  setMessage("");
                }}
              >
                <b>{item.title}</b>
                <span>{item.copy}</span>
              </button>
            ))}
          </div>
          <form onSubmit={submit}>
            <label>
              College code
              <input
                autoComplete="organization"
                value={college}
                onChange={(event) => setCollege(event.target.value)}
                placeholder="e.g. example-medical-college"
              />
            </label>
            <label>
              {role === "student" ? "College ID / roll number" : "Staff ID"}
              <input
                autoComplete="username"
                value={identifier}
                onChange={(event) => setIdentifier(event.target.value)}
                placeholder={
                  role === "student" ? "e.g. MBBS23-1042" : "e.g. FAC-024"
                }
              />
            </label>
            <label>
              Password
              <input
                autoComplete="current-password"
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Your private password"
              />
            </label>
            <button
              className={styles.submit}
              disabled={submitting}
              type="submit"
            >
              {submitting
                ? "Checking your access..."
                : `Continue as ${selected.title}`}
            </button>
          </form>
          {message && (
            <p className={styles.message} role="status">
              {message}
            </p>
          )}
          {oidcEnabled && (
            <button
              className={styles.sso}
              onClick={() => void signIn("institution")}
            >
              Use institutional single sign-on
            </button>
          )}
          <p className={styles.help}>
            First time here? Your college administration will issue a temporary
            credential. You&apos;ll create a private password at first sign-in.
          </p>
        </div>
      </section>
    </main>
  );
}
