import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { askAdvisory, getQueryHistory } from "../services/api";

const HERO_IMG =
  "url('https://images.unsplash.com/photo-1500937386664-56d1dfef3854?auto=format&fit=crop&w=1400&q=85')";

export default function AdvisoryPage({ language, t }) {
  const [query, setQuery] = useState("");
  const [submittedQuery, setSubmittedQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [validationError, setValidationError] = useState("");
  const [history, setHistory] = useState([]);
  const [historyError, setHistoryError] = useState("");

  const loadHistory = useCallback(async () => {
    setHistoryError("");
    const res = await getQueryHistory(6);
    if (res?.success === false) {
      setHistoryError(res.message || "Unable to load history.");
    } else {
      setHistory(res?.history || []);
    }
  }, []);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) {
      setValidationError(t.advisory.emptyError);
      return;
    }

    setValidationError("");
    setSubmittedQuery(trimmed);
    setLoading(true);
    setResult(null);

    const data = await askAdvisory(trimmed, language);
    setResult(data);
    setLoading(false);
    loadHistory();
  };

  const detectedTopic = result?.data?.intent;

  return (
    <>
      <div className="back-bar">
        <Link to="/system" className="btn btn-secondary btn-sm">
          {t.common.backSystem}
        </Link>
      </div>

      <section className="page-hero" style={{ "--hero-img": HERO_IMG }}>
        <h1>🤖 {t.advisory.title}</h1>
        <p>{t.advisory.desc}</p>
      </section>

      <div className="card" style={{ marginBottom: "1.4rem" }}>
        <form onSubmit={handleSubmit}>
          <div className="form-row">
            <div className="form-row-grow">
              <label htmlFor="advisory-query">{t.advisory.label}</label>
              <input
                id="advisory-query"
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={t.advisory.placeholder}
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading}
            >
              {loading ? t.advisory.loading : `🤖 ${t.advisory.submit}`}
            </button>
          </div>
        </form>

        {validationError && (
          <div className="alert alert-warning" role="alert">
            {validationError}
          </div>
        )}

        {submittedQuery && result && (
          <div
            className="helper-text"
            style={{
              marginTop: "0.95rem",
              display: "flex",
              alignItems: "center",
              gap: "0.65rem",
              flexWrap: "wrap",
            }}
          >
            <span>
              <strong>{t.common.submittedQuery}</strong> {submittedQuery}
            </span>
            {detectedTopic && (
              <span className="badge badge-info">
                {t.advisory.topicLabel}: {detectedTopic}
              </span>
            )}
          </div>
        )}

        {result && !result.success && (
          <div className="alert alert-error" role="alert">
            {result.message}
          </div>
        )}

        {result?.success && (
          <div className="alert alert-success">{result.message}</div>
        )}
      </div>

      <section className="card">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: "0.75rem",
            marginBottom: "0.85rem",
            flexWrap: "wrap",
          }}
        >
          <h2 style={{ color: "var(--brand)", margin: 0, fontSize: "1.2rem" }}>
            {t.advisory.historyTitle}
          </h2>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={loadHistory}
          >
            ↻ {t.advisory.refreshHistory}
          </button>
        </div>

        {historyError && (
          <div className="alert alert-warning" role="alert">
            {historyError}
          </div>
        )}

        {!historyError && history.length === 0 && (
          <p className="helper-text" style={{ margin: 0 }}>
            {t.advisory.noHistory}
          </p>
        )}

        {history.map((item) => (
          <div
            key={item.id || `${item.service}-${item.created_at}`}
            className="history-item"
          >
            <span className="history-tag">{item.service}</span>
            <strong>{item.query_text}</strong>
            <span style={{ color: "var(--text-muted)" }}>
              → {item.result_summary}
            </span>
          </div>
        ))}
      </section>
    </>
  );
}
