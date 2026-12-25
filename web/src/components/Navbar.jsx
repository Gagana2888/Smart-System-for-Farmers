import React from "react";
import { Link } from "react-router-dom";
import { Moon, Sun } from "lucide-react";
import { LANGUAGES } from "../i18n/translations";

export default function Navbar({
  language,
  onLanguageChange,
  theme,
  onThemeToggle,
  t,
  minimal = false,
}) {
  const isDark = theme === "dark";

  return (
    <header className={`navbar ${minimal ? "navbar-glass" : ""}`}>
      <div className="navbar-inner">
        <Link to="/" className="brand-link">
          <span className="brand-icon" aria-hidden="true">
            🌾
          </span>
          <span>{t.brand}</span>
        </Link>

        <div className="nav-controls" style={{ marginLeft: "auto" }}>
          {!minimal && (
            <button
              type="button"
              className="theme-toggle-btn"
              onClick={onThemeToggle}
              aria-label={isDark ? t.theme.switchToLight : t.theme.switchToDark}
              title={isDark ? t.theme.switchToLight : t.theme.switchToDark}
            >
              {isDark ? (
                <>
                  <Sun size={16} aria-hidden="true" />
                  <span>{t.theme.dayLabel}</span>
                </>
              ) : (
                <>
                  <Moon size={16} aria-hidden="true" />
                  <span>{t.theme.nightLabel}</span>
                </>
              )}
            </button>
          )}

          <select
            className="lang-select"
            aria-label="Language"
            value={language}
            onChange={(e) => onLanguageChange(e.target.value)}
          >
            {LANGUAGES.map((lang) => (
              <option key={lang.value} value={lang.value}>
                {lang.label}
              </option>
            ))}
          </select>
        </div>
      </div>
    </header>
  );
}
