import React from "react";

export default function LoadingScreen({ t }) {
  return (
    <div className="splash-screen" role="status" aria-live="polite">
      <div className="splash-card">
        <div className="splash-logo" aria-hidden="true">
          🌾
        </div>
        <h1 className="splash-title">{t.brand}</h1>
        <p className="splash-subtitle">{t.common.loadingSubtitle}</p>
        <div className="splash-bar">
          <div className="splash-bar-fill" />
        </div>
      </div>
    </div>
  );
}
