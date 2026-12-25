import React, { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import AudioPlayer from "../components/AudioPlayer";
import { useContinuousSpeech } from "../hooks/useContinuousSpeech";
import { listSchemes, searchScheme } from "../services/api";

const HERO_IMG =
  "url('https://commons.wikimedia.org/wiki/Special:Redirect/file/P.%20Chidambaram%20handing%20over%20the%20policy%20papers%20and%20card%20to%20a%20farmer%2C%20at%20the%20launch%20of%20the%20Mediclaim%20facility%20for%20Farmers%2C%20under%20the%20Dena%20Kisan%20Credit%20Card%20Scheme%2C%20in%20New%20Delhi.%20The%20Minister%20of%20State%20for%20Finance%20%281%29.jpg')";

export default function SchemesPage({ language, t }) {
  const [catalog, setCatalog] = useState([]);
  const [portalUrl, setPortalUrl] = useState("");
  const [portalNote, setPortalNote] = useState("");
  const [catalogError, setCatalogError] = useState("");
  const [catalogLoading, setCatalogLoading] = useState(true);

  const [query, setQuery] = useState("");
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [searching, setSearching] = useState(false);
  const [searchResult, setSearchResult] = useState(null);
  const [validationError, setValidationError] = useState("");
  const [voiceError, setVoiceError] = useState("");

  useEffect(() => {
    let active = true;
    setCatalogLoading(true);
    setCatalogError("");

    listSchemes(language).then((res) => {
      if (!active) return;
      if (res?.success === false) {
        setCatalogError(res.message || "Unable to load schemes.");
        setCatalog([]);
      } else {
        setCatalog(res?.schemes || []);
        setPortalUrl(res?.live_portal_url || "");
        setPortalNote(res?.live_portal_note || "");
      }
      setCatalogLoading(false);
    });

    return () => {
      active = false;
    };
  }, [language]);

  const appendTranscript = useCallback((chunk) => {
    setQuery((prev) => (prev ? `${prev} ${chunk}` : chunk));
    setShowSuggestions(true);
    setValidationError("");
  }, []);

  const handleVoiceError = useCallback(
    (code) => {
      if (code === "unsupported") setVoiceError(t.advisory.micUnsupported);
      else setVoiceError(t.advisory.micError);
    },
    [t]
  );

  const speech = useContinuousSpeech({
    language,
    onTranscript: appendTranscript,
    onError: handleVoiceError,
  });

  // Live instant autocomplete suggestions as the user types
  const suggestions = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return [];
    return catalog.filter((scheme) => {
      const hay = [
        scheme.name,
        ...(scheme.aliases || []),
        scheme.benefit,
        scheme.eligibility,
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      return hay.includes(q);
    });
  }, [catalog, query]);

  const runSearch = async (term) => {
    const trimmed = term.trim();
    if (!trimmed) {
      setValidationError(t.schemes.emptyQuery);
      return;
    }

    setValidationError("");
    setShowSuggestions(false);
    setSearching(true);
    setSearchResult(null);

    const data = await searchScheme(trimmed, language);
    setSearchResult(data);
    setSearching(false);
  };

  const handleSearch = (e) => {
    e.preventDefault();
    if (speech.isListening) speech.stop();
    runSearch(query);
  };

  const handlePickSuggestion = (scheme) => {
    const chosen = scheme.name;
    setQuery(chosen);
    setShowSuggestions(false);
    runSearch(scheme.aliases?.[0] || chosen);
  };

  return (
    <>
      <div className="back-bar">
        <Link to="/system" className="btn btn-secondary btn-sm">
          {t.common.backSystem}
        </Link>
      </div>

      <section className="page-hero" style={{ "--hero-img": HERO_IMG }}>
        <h1>🏛 {t.schemes.title}</h1>
        <p>{t.schemes.desc}</p>
      </section>

      {portalNote && (
        <div
          className="alert alert-info"
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: "1rem",
            flexWrap: "wrap",
          }}
        >
          <span>{portalNote}</span>
          {portalUrl && (
            <a
              href={portalUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-primary btn-sm"
            >
              🌐 {t.schemes.portalBtn}
            </a>
          )}
        </div>
      )}

      <div className="card" style={{ marginBottom: "1.4rem" }}>
        <form onSubmit={handleSearch}>
          <div className="form-row">
            <div className="form-row-grow autocomplete-wrap">
              <label htmlFor="scheme-search">{t.schemes.label}</label>
              <input
                id="scheme-search"
                type="text"
                autoComplete="off"
                value={query}
                onFocus={() => setShowSuggestions(true)}
                onChange={(e) => {
                  setQuery(e.target.value);
                  setShowSuggestions(true);
                }}
                placeholder={t.schemes.placeholder}
              />

              {showSuggestions && query.trim() && suggestions.length > 0 && (
                <div
                  className="autocomplete-dropdown"
                  role="listbox"
                  aria-label={t.schemes.suggestionsLabel}
                >
                  {suggestions.map((scheme) => (
                    <button
                      key={scheme.name}
                      type="button"
                      className="autocomplete-item"
                      role="option"
                      onClick={() => handlePickSuggestion(scheme)}
                    >
                      <span className="autocomplete-title">🏛 {scheme.name}</span>
                      <span className="autocomplete-sub">
                        {scheme.benefit?.slice(0, 95)}
                        {scheme.benefit && scheme.benefit.length > 95 ? "…" : ""}
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>

            <button
              type="button"
              className={`btn ${
                speech.isListening ? "btn-mic-active" : "btn-secondary"
              }`}
              onClick={() => {
                setVoiceError("");
                speech.toggle();
              }}
            >
              🎤 {speech.isListening ? t.common.stopListening : t.common.speak}
            </button>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={searching}
            >
              {searching ? t.schemes.searching : `🔍 ${t.schemes.search}`}
            </button>

            {(query || searchResult) && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => {
                  setQuery("");
                  setSearchResult(null);
                  setValidationError("");
                  setShowSuggestions(false);
                }}
              >
                {t.schemes.clear}
              </button>
            )}
          </div>
        </form>

        {speech.isListening && (
          <div className="listening-banner" role="status">
            <span className="pulse-dot" aria-hidden="true" />
            <span>
              {t.common.listening}
              {speech.interimText ? ` — “${speech.interimText}”` : ""}
            </span>
          </div>
        )}

        {voiceError && (
          <div className="alert alert-warning" role="alert">
            {voiceError}
          </div>
        )}

        {validationError && (
          <div className="alert alert-warning" role="alert">
            {validationError}
          </div>
        )}

        {searchResult && !searchResult.success && (
          <div className="alert alert-error" role="alert">
            {searchResult.message === "scheme_not_found"
              ? t.schemes.notFound
              : searchResult.message}
          </div>
        )}

        {searchResult?.success && (
          <div style={{ marginTop: "0.85rem" }}>
            <div className="alert alert-success">
              {searchResult.message}
              {searchResult.data?.scheme?.url && (
                <div style={{ marginTop: "0.65rem" }}>
                  <a
                    href={searchResult.data.scheme.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn btn-primary btn-sm"
                  >
                    {t.schemes.officialLink}
                  </a>
                </div>
              )}
            </div>
            <AudioPlayer audioUrl={searchResult.audio_url} t={t} autoPlay />
          </div>
        )}
      </div>

      <h2 style={{ color: "var(--brand)", margin: "0 0 0.85rem" }}>
        {t.schemes.catalogTitle}
      </h2>

      {catalogLoading && <p>{t.schemes.loadingCatalog}</p>}
      {catalogError && (
        <div className="alert alert-error" role="alert">
          {catalogError}
        </div>
      )}

      <div className="grid-2">
        {catalog.map((scheme) => (
          <article key={scheme.name} className="card scheme-card">
            <h3>🏛 {scheme.name}</h3>
            <p>
              <strong>{t.schemes.benefit}:</strong> {scheme.benefit}
            </p>
            {scheme.eligibility && (
              <p>
                <strong>{t.schemes.eligibility}:</strong> {scheme.eligibility}
              </p>
            )}
            <a
              href={scheme.url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-secondary btn-sm"
              style={{ marginTop: "0.5rem" }}
            >
              {t.schemes.officialLink}
            </a>
          </article>
        ))}
      </div>
    </>
  );
}
