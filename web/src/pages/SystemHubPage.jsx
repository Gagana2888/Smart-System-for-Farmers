import React from "react";
import { Link } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  Bot,
  Camera,
  CloudSun,
  Landmark,
  Sprout,
} from "lucide-react";

const ICON_MAP = {
  camera: Camera,
  weather: CloudSun,
  crop: Sprout,
  schemes: Landmark,
  advisory: Bot,
};

export default function SystemHubPage({ t }) {
  return (
    <>
      <div className="back-bar">
        <Link to="/" className="btn btn-secondary btn-sm">
          <ArrowLeft size={16} aria-hidden="true" /> {t.common.backOverview.replace(/^←\s*/, "")}
        </Link>
      </div>

      <section className="page-hero">
        <h1>🌾 {t.systemHub.title}</h1>
        <p>{t.systemHub.desc}</p>
      </section>

      <div className="bento-grid">
        {t.systemHub.cards.map((item) => {
          const Icon = ICON_MAP[item.key] || Sprout;
          return (
            <Link
              key={item.to}
              to={item.to}
              className={`card bento-card ${
                item.featured ? "bento-featured" : ""
              }`}
            >
              <div className="bento-card-top">
                <div
                  className={`bento-icon-wrap ${
                    item.featured ? "bento-icon-light" : ""
                  }`}
                >
                  <Icon size={24} aria-hidden="true" />
                </div>
                <span
                  className={`badge ${
                    item.featured ? "badge-bento-light" : "badge-success"
                  }`}
                >
                  {item.tag}
                </span>
              </div>
              <h3>{item.title}</h3>
              <p>{item.desc}</p>
              <span className="bento-cta">
                {t.common.openService}{" "}
                <ArrowRight size={15} aria-hidden="true" />
              </span>
            </Link>
          );
        })}
      </div>
    </>
  );
}
