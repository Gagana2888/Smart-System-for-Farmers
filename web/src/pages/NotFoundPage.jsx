import React from "react";
import { Link } from "react-router-dom";

export default function NotFoundPage({ t }) {
  return (
    <div className="card" style={{ textAlign: "center", padding: "3rem 1.5rem", marginTop: "1rem" }}>
      <div style={{ fontSize: "3.2rem", marginBottom: "0.5rem" }} aria-hidden="true">
        🌾
      </div>
      <div
        style={{
          fontSize: "3.2rem",
          fontWeight: 900,
          color: "var(--brand)",
          lineHeight: 1,
        }}
      >
        404
      </div>
      <h1 style={{ color: "var(--text-primary)", margin: "0.75rem 0 0.45rem" }}>
        {t.notFound.title}
      </h1>
      <p style={{ color: "var(--text-muted)", maxWidth: "480px", margin: "0 auto 1.4rem" }}>
        {t.notFound.desc}
      </p>
      <div style={{ display: "flex", gap: "0.75rem", justifyContent: "center", flexWrap: "wrap" }}>
        <Link to="/" className="btn btn-primary">
          {t.notFound.backBtn}
        </Link>
        <Link to="/system" className="btn btn-secondary">
          {t.notFound.systemBtn}
        </Link>
      </div>
    </div>
  );
}
