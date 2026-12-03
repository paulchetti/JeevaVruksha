import Link from "next/link";

const outcomes = [
  [
    "Practise safely",
    "Work through clinical decisions without putting a real patient at risk.",
  ],
  [
    "Think visibly",
    "Build a clinical story from history, observations, investigations, and a plan.",
  ],
  [
    "Learn together",
    "Give faculty a clearer view of where a class is progressing and where it needs support.",
  ],
];

const audiences = [
  {
    label: "For students",
    title: "Turn knowledge into clinical judgement.",
    copy: "Enter a patient encounter, ask focused questions, choose investigations, and reflect on each decision in a calm learning space.",
    action: "Student sign in",
  },
  {
    label: "For faculty",
    title: "See learning before the ward round.",
    copy: "Create clinically reviewed cases, follow learner progress, and identify concepts that need a better teaching conversation.",
    action: "Faculty sign in",
  },
  {
    label: "For colleges",
    title: "A safer foundation for simulation teaching.",
    copy: "Manage learner access, faculty roles, and institutional content from one accountable administrative workspace.",
    action: "Administrator sign in",
  },
];

export default function Home() {
  return (
    <main className="public-site">
      <nav className="public-nav" aria-label="Primary navigation">
        <Link className="public-brand" href="/">
          <span aria-hidden="true">D</span>
          <b>DaignoSim</b>
        </Link>
        <div className="public-nav-links">
          <a href="#how-it-works">How it works</a>
          <a href="#for-your-role">For your role</a>
          <a href="#safety">Safety</a>
        </div>
        <Link className="nav-sign-in" href="/login">
          Sign in
        </Link>
      </nav>

      <section className="public-hero">
        <div className="hero-copy">
          <p className="eyebrow">CLINICAL SIMULATION FOR MEDICAL EDUCATION</p>
          <h1>
            Learn to make the <em>next right decision.</em>
          </h1>
          <p className="hero-lede">
            DaignoSim gives medical students a protected place to practise
            clinical reasoning before they meet real patients. Every encounter
            is designed for reflection, not risk.
          </p>
          <div className="hero-actions">
            <Link className="hero-primary" href="/login">
              Enter your learning space
            </Link>
            <a className="hero-secondary" href="#how-it-works">
              Explore the approach
            </a>
          </div>
          <p className="hero-note">
            For education and simulation only. Never for real patient care.
          </p>
        </div>
        <div
          className="hero-scene"
          aria-label="Illustration of a simulated clinical encounter"
        >
          <div className="scene-label">TODAY&apos;S LEARNING SPACE</div>
          <div className="scene-patient">
            <div className="patient-mark">+</div>
            <div>
              <span>SIMULATED PATIENT</span>
              <strong>Clinical encounter</strong>
            </div>
          </div>
          <div className="scene-monitor">
            <div className="monitor-head">
              <span>OBSERVATIONS</span>
              <i>LIVE</i>
            </div>
            <div className="pulse-line" aria-hidden="true" />
            <div className="monitor-values">
              <b>94</b>
              <span>
                SpO₂
                <br />
                room air
              </span>
              <b>104</b>
              <span>
                pulse
                <br />
                bpm
              </span>
            </div>
          </div>
          <div className="scene-reflection">
            <span>01</span>
            <p>Notice. Ask. Reason. Act.</p>
          </div>
        </div>
      </section>

      <section
        className="public-trust"
        aria-label="DaignoSim learning principles"
      >
        {outcomes.map(([title, copy], index) => (
          <article key={title}>
            <span>0{index + 1}</span>
            <div>
              <h2>{title}</h2>
              <p>{copy}</p>
            </div>
          </article>
        ))}
      </section>

      <section className="public-story" id="how-it-works">
        <div className="story-heading">
          <p className="eyebrow">BUILT AROUND THE LEARNING MOMENT</p>
          <h2>More than a case library.</h2>
          <p>
            DaignoSim is structured around the decisions students need to
            make—not a checklist to race through.
          </p>
        </div>
        <ol className="learning-steps">
          <li>
            <span>01</span>
            <div>
              <h3>Meet the patient</h3>
              <p>
                Start with the story in front of you: the setting, concern, and
                first observations.
              </p>
            </div>
          </li>
          <li>
            <span>02</span>
            <div>
              <h3>Explore deliberately</h3>
              <p>
                Ask questions, assess findings, and request only the
                investigations that help you reason forward.
              </p>
            </div>
          </li>
          <li>
            <span>03</span>
            <div>
              <h3>Commit and reflect</h3>
              <p>
                Document your thinking, make a clinical choice, and use the
                debrief to improve the next encounter.
              </p>
            </div>
          </li>
        </ol>
      </section>

      <section className="public-audiences" id="for-your-role">
        <div className="audience-intro">
          <p className="eyebrow">ONE PLATFORM, THREE CLEAR RESPONSIBILITIES</p>
          <h2>Designed for the whole learning team.</h2>
        </div>
        <div className="audience-grid">
          {audiences.map((audience, index) => (
            <article
              className={`audience-card audience-${index + 1}`}
              key={audience.label}
            >
              <p>{audience.label}</p>
              <h3>{audience.title}</h3>
              <span>{audience.copy}</span>
              <Link href="/login">{audience.action}</Link>
            </article>
          ))}
        </div>
      </section>

      <section className="public-safety" id="safety">
        <div>
          <p className="eyebrow">A RESPONSIBLE LEARNING BOUNDARY</p>
          <h2>Simulation is where uncertainty belongs.</h2>
        </div>
        <p>
          DaignoSim supports supervised education, repeat practice, and
          constructive feedback. It does not replace local protocols, clinical
          supervision, professional judgement, or real-world patient care.
        </p>
      </section>

      <footer className="public-footer">
        <Link className="public-brand" href="/">
          <span aria-hidden="true">D</span>
          <b>DaignoSim</b>
        </Link>
        <p>Clinical learning, deliberately practised.</p>
        <Link href="/login">Institutional sign in</Link>
      </footer>
    </main>
  );
}
