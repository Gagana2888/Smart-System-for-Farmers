import React, { useState } from "react";
import { Camera, Compass, Globe, Mic, Sparkles, X } from "lucide-react";

const STEP_ICONS = [Globe, Compass, Mic, Camera];

export default function AutoTutorial({ t, onClose }) {
  const [stepIndex, setStepIndex] = useState(0);
  const steps = t.autoTutorial.steps;
  const step = steps[stepIndex] || steps[0];
  const Icon = STEP_ICONS[stepIndex] || Globe;
  const isLast = stepIndex === steps.length - 1;

  const markSeenAndClose = () => {
    try {
      localStorage.setItem("ssf_system_tutorial_seen", "1");
    } catch {
      // ignore storage restrictions
    }
    onClose();
  };

  return (
    <div
      className="tutorial-overlay"
      role="dialog"
      aria-modal="true"
      aria-labelledby="auto-tutorial-title"
    >
      <div className="tutorial-modal">
        <div className="tutorial-modal-top">
          <span className="tutorial-modal-badge">
            <Sparkles size={14} aria-hidden="true" />
            {step.badge}
          </span>
          <button
            type="button"
            className="tutorial-close-btn"
            aria-label={t.autoTutorial.closeAria}
            onClick={() => markSeenAndClose()}
          >
            <X size={18} />
          </button>
        </div>

        <div className="tutorial-modal-icon">
          <Icon size={30} strokeWidth={2.2} aria-hidden="true" />
        </div>

        <h2 id="auto-tutorial-title" className="tutorial-modal-title">
          {step.title}
        </h2>
        <p className="tutorial-modal-desc">{step.desc}</p>
        <div className="tutorial-modal-hint">{step.highlight}</div>

        <div className="tutorial-dots" aria-hidden="true">
          {steps.map((item, idx) => (
            <span
              key={item.badge}
              className={`tutorial-dot ${idx === stepIndex ? "active" : ""}`}
            />
          ))}
        </div>

        <div className="tutorial-modal-actions">
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => markSeenAndClose()}
          >
            {t.autoTutorial.skip}
          </button>
          {isLast ? (
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => markSeenAndClose()}
            >
              {t.autoTutorial.finish}
            </button>
          ) : (
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => setStepIndex((i) => i + 1)}
            >
              {t.autoTutorial.next}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
