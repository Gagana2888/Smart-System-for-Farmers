import React from "react";
import { Link } from "react-router-dom";

export default function TermsPage({ t }) {
  return (
    <>
      <div className="back-bar">
        <Link to="/" className="btn btn-secondary btn-sm">
          {t.common.backHome}
        </Link>
      </div>
      <section className="page-hero">
        <h1>📄 {t.footer.terms}</h1>
        <p>Guidelines for using Smart System for Farmers responsibly.</p>
      </section>
      <div className="card legal-content">
        <h2>1. Advisory Nature of Recommendations</h2>
        <p>
          Crop recommendations, weather advice, and soil suitability notes are educational and
          decision-support tools generated from machine learning models and public weather feeds.
          Always confirm critical farm decisions with a certified soil health test or local
          agricultural extension officer.
        </p>
        <h2>2. Government Scheme Information</h2>
        <p>
          Scheme summaries are provided for quick discovery and link directly to official Government
          of India portals (such as <code>pmkisan.gov.in</code>, <code>pmfby.gov.in</code>, and{" "}
          <code>myscheme.gov.in</code>). Final eligibility rules and application procedures are
          governed exclusively by the respective official portals.
        </p>
        <h2>3. Acceptable Use</h2>
        <p>
          Do not abuse external APIs, bypass rate limits, or submit unlawful content. Users are
          responsible for keeping their own <code>OPENWEATHER_API_KEY</code> secret inside{" "}
          <code>.env</code>.
        </p>
        <h2>4. No Warranty</h2>
        <p>
          This software is provided as-is for agricultural assistance and learning without warranties
          regarding yield guarantees or uninterrupted third-party API availability.
        </p>
      </div>
    </>
  );
}
