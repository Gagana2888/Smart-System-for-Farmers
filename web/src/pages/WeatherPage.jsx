import React, { useState } from "react";
import { Link } from "react-router-dom";
import { queryWeather } from "../services/api";

const HERO_IMG =
  "url('https://images.unsplash.com/photo-1534088568595-a066f410bcda?auto=format&fit=crop&w=1400&q=85')";

export default function WeatherPage({ language, t }) {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [submittedQuery, setSubmittedQuery] = useState("");
  const [result, setResult] = useState(null);
  const [validationError, setValidationError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) {
      setValidationError(t.weather.emptyError);
      return;
    }

    setValidationError("");
    setSubmittedQuery(trimmed);
    setLoading(true);
    setResult(null);

    const data = await queryWeather(trimmed, language);
    setResult(data);
    setLoading(false);
  };

  const weatherData = result?.success ? result.data : null;
  const errorMessage =
    result && !result.success
      ? result.message === "not_weather_query"
        ? t.weather.notWeather
        : result.message === "city_not_detected"
        ? t.weather.cityMissing
        : result.message
      : "";

  const isMissingKey =
    errorMessage &&
    /OPENWEATHER_API_KEY|API key is missing|Invalid OpenWeather API key/i.test(
      errorMessage
    );

  return (
    <>
      <div className="back-bar">
        <Link to="/system" className="btn btn-secondary btn-sm">
          {t.common.backSystem}
        </Link>
      </div>

      <section className="page-hero" style={{ "--hero-img": HERO_IMG }}>
        <h1>🌤 {t.weather.title}</h1>
        <p>{t.weather.desc}</p>
      </section>

      <div className="card">
        <form onSubmit={handleSubmit}>
          <div className="form-row">
            <div className="form-row-grow">
              <label htmlFor="weather-query">{t.weather.label}</label>
              <input
                id="weather-query"
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={t.weather.placeholder}
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading}
            >
              {loading ? t.weather.loading : `🔍 ${t.weather.submit}`}
            </button>
          </div>
        </form>

        {validationError && (
          <div className="alert alert-warning" role="alert">
            {validationError}
          </div>
        )}

        {submittedQuery && result && (
          <div className="helper-text" style={{ marginTop: "0.9rem" }}>
            <strong>{t.common.submittedQuery}</strong> {submittedQuery}
          </div>
        )}

        {isMissingKey && (
          <div className="alert alert-info" role="status">
            <strong>🔑 {t.weather.setupHeading}</strong>{" "}
            {t.weather.missingKeyNotice}
          </div>
        )}

        {errorMessage && !isMissingKey && (
          <div className="alert alert-error" role="alert">
            {errorMessage}
          </div>
        )}

        {weatherData && (
          <div style={{ marginTop: "1.1rem" }}>
            <div className="grid-metrics">
              <div className="metric-box">
                <div className="metric-label">{t.weather.metrics.city}</div>
                <div className="metric-value">{weatherData.city}</div>
              </div>
              <div className="metric-box">
                <div className="metric-label">{t.weather.metrics.temp}</div>
                <div className="metric-value">{weatherData.temperature}°C</div>
              </div>
              <div className="metric-box">
                <div className="metric-label">{t.weather.metrics.condition}</div>
                <div className="metric-value" style={{ fontSize: "1.08rem" }}>
                  {weatherData.condition}
                </div>
              </div>
              <div className="metric-box">
                <div className="metric-label">{t.weather.metrics.humidity}</div>
                <div className="metric-value">{weatherData.humidity}%</div>
              </div>
              <div className="metric-box">
                <div className="metric-label">{t.weather.metrics.wind}</div>
                <div className="metric-value">{weatherData.wind_speed} m/s</div>
              </div>
              <div className="metric-box">
                <div className="metric-label">{t.weather.metrics.rainfall}</div>
                <div className="metric-value">{weatherData.rainfall} mm</div>
              </div>
            </div>

            <div className="alert alert-success">
              <strong>🌾 {t.weather.adviceTitle}:</strong>{" "}
              {result.message || weatherData.advice}
            </div>
          </div>
        )}
      </div>
    </>
  );
}
