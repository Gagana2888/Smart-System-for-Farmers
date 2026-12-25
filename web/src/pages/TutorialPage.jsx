import React, { useState } from "react";
import { Link } from "react-router-dom";

export default function TutorialPage({ t }) {
  const [activeStep, setActiveStep] = useState(0);
  const steps = t.tutorial.steps;
  const current = steps[activeStep] || steps[0];

  return (
    <>
      <div className="back-bar">
        <Link to="/" className="btn btn-secondary btn-sm">
          {t.common.backHome}
        </Link>
      </div>

      <section className="page-hero">
        <h1>📘 {t.tutorial.title}</h1>
        <p>{t.tutorial.desc}</p>
      </section>

      <div className="tutorial-layout">
        <div className="tutorial-list" role="tablist" aria-label="Tutorial steps">
          {steps.map((step, idx) => (
            <button
              key={step.num}
              type="button"
              role="tab"
              aria-selected={idx === activeStep}
              className={`tutorial-tab ${idx === activeStep ? "active" : ""}`}
              onClick={() => setActiveStep(idx)}
            >
              <span className="tutorial-tab-num">{step.num}</span>
              <span>
                {step.icon} {step.title}
              </span>
            </button>
          ))}
        </div>

        <div className="card tutorial-detail">
          <div className="tutorial-badge">
            Step {current.num} / {steps.length}
          </div>
          <h2 style={{ color: "var(--brand)", margin: "0.4rem 0 0.7rem" }}>
            {current.icon} {current.title}
          </h2>
          <p style={{ fontSize: "1.02rem", margin: "0 0 0.9rem" }}>
            {current.desc}
          </p>
          <div className="alert alert-info" style={{ marginBottom: "1.2rem" }}>
            <strong>Tip:</strong> {current.tip}
          </div>

          <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", justifyContent: "space-between" }}>
            <div style={{ display: "flex", gap: "0.5rem" }}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                disabled={activeStep === 0}
                onClick={() => setActiveStep((s) => Math.max(0, s - 1))}
              >
                ← Previous
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                disabled={activeStep === steps.length - 1}
                onClick={() =>
                  setActiveStep((s) => Math.min(steps.length - 1, s + 1))
                }
              >
                Next →
              </button>
            </div>
            <Link to={current.to} className="btn btn-primary btn-sm">
              {t.tutorial.openTool}
            </Link>
          </div>
        </div>
      </div>

      <section className="section" style={{ marginTop: "1.6rem" }}>
        <div className="grid-2">
          {steps.map((step) => (
            <div key={`card-${step.num}`} className="card">
              <h3 style={{ margin: "0 0 0.35rem", color: "var(--brand)" }}>
                {step.num}. {step.icon} {step.title}
              </h3>
              <p style={{ margin: "0 0 0.65rem", fontSize: "0.92rem" }}>
                {step.desc}
              </p>
              <Link to={step.to}>{t.tutorial.openTool}</Link>
            </div>
          ))}
        </div>
      </section>
    </>
  );
}
