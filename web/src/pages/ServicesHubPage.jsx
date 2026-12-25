import React from "react";
import { Link } from "react-router-dom";
import KioskWidget from "../components/KioskWidget";

export default function ServicesHubPage({ language, t, backendStatus }) {
  return (
    <>
      <div className="back-bar">
        <Link to="/" className="btn btn-secondary btn-sm">
          {t.common.backHome}
        </Link>
      </div>

      <section className="page-hero">
        <h1>📋 {t.servicesHub.title}</h1>
        <p>{t.servicesHub.desc}</p>
      </section>

      <section className="section">
        <div className="grid-2">
          {t.landing.cards.map((card) => (
            <Link key={card.to} to={card.to} className="card service-card">
              <div className="service-card-icon" aria-hidden="true">
                {card.icon}
              </div>
              <h3>{card.title}</h3>
              <p>{card.desc}</p>
              <span className="service-card-cta">{t.common.openService}</span>
            </Link>
          ))}
        </div>
      </section>

      <section className="section">
        <h2 style={{ color: "var(--brand)", margin: "0 0 0.35rem" }}>
          📷 {t.servicesHub.kioskTitle}
        </h2>
        <p className="helper-text" style={{ margin: "0 0 0.85rem" }}>
          {t.servicesHub.kioskDesc}
        </p>
        <KioskWidget language={language} t={t} backendStatus={backendStatus} />
      </section>
    </>
  );
}
