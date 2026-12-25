import React from "react";
import { Link } from "react-router-dom";

export default function Footer({ t }) {
  return (
    <footer className="footer">
      <div className="footer-inner footer-grid">
        <div>
          <strong style={{ color: "#ffffff", fontSize: "1.02rem" }}>
            🌾 {t.brand}
          </strong>
          <p style={{ margin: "0.35rem 0 0", color: "#d1fae5", fontSize: "0.88rem" }}>
            {t.landing.footerNote}
          </p>
        </div>

        <div className="footer-links">
          <Link to="/system">Dashboard</Link>
          <Link to="/camera">Crop Doctor</Link>
          <Link to="/weather">{t.nav.weather}</Link>
          <Link to="/crop">{t.nav.crop}</Link>
          <Link to="/schemes">{t.nav.schemes}</Link>
          <Link to="/advisory">{t.nav.advisory}</Link>
        </div>

        <div className="footer-links">
          <Link to="/privacy">{t.footer.privacy}</Link>
          <Link to="/terms">{t.footer.terms}</Link>
          <Link to="/faq">{t.footer.faq}</Link>
          <Link to="/contact">{t.footer.contact}</Link>
        </div>
      </div>
    </footer>
  );
}
