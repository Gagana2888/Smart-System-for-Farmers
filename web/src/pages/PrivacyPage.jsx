import React from "react";
import { Link } from "react-router-dom";

export default function PrivacyPage({ t }) {
  return (
    <>
      <div className="back-bar">
        <Link to="/" className="btn btn-secondary btn-sm">
          {t.common.backHome}
        </Link>
      </div>
      <section className="page-hero">
        <h1>🔒 {t.footer.privacy}</h1>
        <p>How Smart System for Farmers handles your queries, voice input, and camera data.</p>
      </section>
      <div className="card legal-content">
        <h2>1. Data We Process</h2>
        <p>
          Queries submitted through Weather, Crop Recommendation, Government Schemes, and AI Advisory
          are stored locally in your SQLite database (<code>database/farming_app.db</code>) solely to show
          your recent query history.
        </p>
        <h2>2. Voice & Microphone Input</h2>
        <p>
          Continuous voice recognition uses your browser&apos;s built-in Web Speech API. Audio is only
          captured while you explicitly click <strong>Start Speaking</strong> and stops immediately
          when you click <strong>Stop Listening</strong>.
        </p>
        <h2>3. Camera / Kiosk Detection</h2>
        <p>
          Webcam frames for YOLO11n person detection are processed locally in memory by your backend
          server. Frames are never uploaded to external servers or saved to disk.
        </p>
        <h2>4. External Services</h2>
        <p>
          Live weather queries contact OpenWeatherMap when <code>OPENWEATHER_API_KEY</code> is
          configured. Official government scheme links redirect directly to verified{" "}
          <code>.gov.in</code> portals in a new browser tab.
        </p>
        <p className="helper-text">Last updated: December 2026</p>
      </div>
    </>
  );
}
