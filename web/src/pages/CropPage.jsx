import React, { useState } from "react";
import { Link } from "react-router-dom";
import {
  getSoilLabel,
  getStateLabel,
  INDIAN_STATES,
  SOIL_TYPES,
} from "../i18n/translations";
import { recommendCrop } from "../services/api";

const HERO_IMG =
  "url('https://images.unsplash.com/photo-1625246333195-78d9c38ad449?auto=format&fit=crop&w=1400&q=85')";

const SEASONS = ["Kharif", "Rabi", "Zaid", "Whole Year"];

export default function CropPage({ language, t }) {
  const [mode, setMode] = useState("basic"); // "basic" | "advanced"
  const [weatherMode, setWeatherMode] = useState("live"); // "live" | "manual"
  const [city, setCity] = useState("");
  const [stateName, setStateName] = useState("Karnataka");
  const [soilType, setSoilType] = useState("Alluvial Soil");
  const [season, setSeason] = useState("Kharif");

  const [N, setN] = useState(50);
  const [P, setP] = useState(50);
  const [K, setK] = useState(50);
  const [ph, setPh] = useState(6.5);
  const [temperature, setTemperature] = useState(26);
  const [humidity, setHumidity] = useState(70);
  const [rainfall, setRainfall] = useState(120);

  const [loading, setLoading] = useState(false);
  const [validationError, setValidationError] = useState("");
  const [result, setResult] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (mode === "basic" && !city.trim() && !stateName) {
      setValidationError(t.crop.missingCity);
      return;
    }
    if (mode === "advanced" && weatherMode === "live" && !city.trim() && !stateName) {
      setValidationError(t.crop.missingCity);
      return;
    }

    setValidationError("");
    setLoading(true);
    setResult(null);

    const payload = {
      city: city.trim(),
      state: stateName,
      soil_type: soilType,
      season,
      mode,
      language,
    };

    if (mode === "advanced") {
      payload.N = Number(N);
      payload.P = Number(P);
      payload.K = Number(K);
      payload.ph = Number(ph);
      if (weatherMode === "manual") {
        payload.temperature = Number(temperature);
        payload.humidity = Number(humidity);
        payload.rainfall = Number(rainfall);
      }
    }

    const data = await recommendCrop(payload);
    setResult(data);
    setLoading(false);
  };

  const cropData = result?.success ? result.data : null;
  const topCandidates = cropData?.top_crops || cropData?.top_candidates || [];
  const locationCity = cropData?.location?.city || cropData?.weather?.city || city;
  const locationState = cropData?.location?.state || cropData?.weather?.state || stateName;

  return (
    <>
      <div className="back-bar">
        <Link to="/system" className="btn btn-secondary btn-sm">
          {t.common.backSystem}
        </Link>
      </div>

      <section className="page-hero" style={{ "--hero-img": HERO_IMG }}>
        <h1>🌱 {t.crop.title}</h1>
        <p>{t.crop.desc}</p>
      </section>

      <div className="card">
        {/* Top Mode Tabs: Basic Mode | Advanced Mode */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: "0.75rem",
            flexWrap: "wrap",
            marginBottom: "1rem",
          }}
        >
          <div className="toggle-group" role="tablist" aria-label="Crop recommendation mode">
            <button
              type="button"
              role="tab"
              aria-selected={mode === "basic"}
              className={`toggle-btn ${mode === "basic" ? "active" : ""}`}
              onClick={() => setMode("basic")}
            >
              ⚡ {t.crop.basicMode}
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === "advanced"}
              className={`toggle-btn ${mode === "advanced" ? "active" : ""}`}
              onClick={() => setMode("advanced")}
            >
              🧪 {t.crop.advancedMode}
            </button>
          </div>

          {mode === "advanced" && (
            <div className="toggle-group" role="tablist" aria-label="Weather input source">
              <button
                type="button"
                className={`toggle-btn ${weatherMode === "live" ? "active" : ""}`}
                onClick={() => setWeatherMode("live")}
              >
                📍 {t.crop.modeLive}
              </button>
              <button
                type="button"
                className={`toggle-btn ${weatherMode === "manual" ? "active" : ""}`}
                onClick={() => setWeatherMode("manual")}
              >
                🌡 {t.crop.modeManual}
              </button>
            </div>
          )}
        </div>

        {mode === "basic" && (
          <p className="helper-text" style={{ marginTop: 0, marginBottom: "1rem" }}>
            {t.crop.basicHint}
          </p>
        )}

        <form onSubmit={handleSubmit}>
          <div className={mode === "basic" ? "grid-2" : "grid-3"} style={{ marginBottom: "1rem" }}>
            <div>
              <label htmlFor="crop-city">{t.crop.city}</label>
              <input
                id="crop-city"
                type="text"
                value={city}
                onChange={(e) => setCity(e.target.value)}
                placeholder={t.crop.cityPlaceholder}
              />
            </div>

            <div>
              <label htmlFor="crop-state">{t.crop.state}</label>
              <select
                id="crop-state"
                value={stateName}
                onChange={(e) => setStateName(e.target.value)}
              >
                <option value="">{t.crop.statePlaceholder}</option>
                {INDIAN_STATES.map((st) => (
                  <option key={st} value={st}>
                    {getStateLabel(st, language)}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="crop-soil">{t.crop.soil}</label>
              <select
                id="crop-soil"
                value={soilType}
                onChange={(e) => setSoilType(e.target.value)}
              >
                {SOIL_TYPES.map((s) => (
                  <option key={s} value={s}>
                    {getSoilLabel(s, language)}
                  </option>
                ))}
              </select>
            </div>

            {mode === "basic" && (
              <div>
                <label htmlFor="crop-season">{t.crop.season}</label>
                <select
                  id="crop-season"
                  value={season}
                  onChange={(e) => setSeason(e.target.value)}
                >
                  {SEASONS.map((sKey) => (
                    <option key={sKey} value={sKey}>
                      {t.crop.seasons?.[sKey] || sKey}
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>

          {mode === "advanced" && (
            <>
              <div className="grid-4" style={{ marginBottom: "1rem" }}>
                <div className="slider-box">
                  <label htmlFor="crop-n">{t.crop.nitrogen}: <strong>{N}</strong></label>
                  <input
                    type="range"
                    min="0"
                    max="140"
                    step="1"
                    value={N}
                    onChange={(e) => setN(e.target.value)}
                    aria-label={t.crop.nitrogen}
                  />
                  <input
                    id="crop-n"
                    type="number"
                    min="0"
                    max="140"
                    step="0.5"
                    value={N}
                    onChange={(e) => setN(e.target.value)}
                  />
                </div>

                <div className="slider-box">
                  <label htmlFor="crop-p">{t.crop.phosphorus}: <strong>{P}</strong></label>
                  <input
                    type="range"
                    min="0"
                    max="145"
                    step="1"
                    value={P}
                    onChange={(e) => setP(e.target.value)}
                    aria-label={t.crop.phosphorus}
                  />
                  <input
                    id="crop-p"
                    type="number"
                    min="0"
                    max="145"
                    step="0.5"
                    value={P}
                    onChange={(e) => setP(e.target.value)}
                  />
                </div>

                <div className="slider-box">
                  <label htmlFor="crop-k">{t.crop.potassium}: <strong>{K}</strong></label>
                  <input
                    type="range"
                    min="0"
                    max="205"
                    step="1"
                    value={K}
                    onChange={(e) => setK(e.target.value)}
                    aria-label={t.crop.potassium}
                  />
                  <input
                    id="crop-k"
                    type="number"
                    min="0"
                    max="205"
                    step="0.5"
                    value={K}
                    onChange={(e) => setK(e.target.value)}
                  />
                </div>

                <div className="slider-box">
                  <label htmlFor="crop-ph">{t.crop.ph}: <strong>{ph}</strong></label>
                  <input
                    type="range"
                    min="3.5"
                    max="10"
                    step="0.1"
                    value={ph}
                    onChange={(e) => setPh(e.target.value)}
                    aria-label={t.crop.ph}
                  />
                  <input
                    id="crop-ph"
                    type="number"
                    min="3.5"
                    max="10"
                    step="0.1"
                    value={ph}
                    onChange={(e) => setPh(e.target.value)}
                  />
                </div>
              </div>

              {weatherMode === "manual" && (
                <div className="grid-3" style={{ marginBottom: "1rem" }}>
                  <div className="slider-box">
                    <label htmlFor="crop-temp">{t.crop.temperature}: <strong>{temperature}°C</strong></label>
                    <input
                      type="range"
                      min="-10"
                      max="60"
                      step="0.5"
                      value={temperature}
                      onChange={(e) => setTemperature(e.target.value)}
                      aria-label={t.crop.temperature}
                    />
                    <input
                      id="crop-temp"
                      type="number"
                      min="-10"
                      max="60"
                      step="0.5"
                      value={temperature}
                      onChange={(e) => setTemperature(e.target.value)}
                    />
                  </div>
                  <div className="slider-box">
                    <label htmlFor="crop-hum">{t.crop.humidity}: <strong>{humidity}%</strong></label>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      step="1"
                      value={humidity}
                      onChange={(e) => setHumidity(e.target.value)}
                      aria-label={t.crop.humidity}
                    />
                    <input
                      id="crop-hum"
                      type="number"
                      min="0"
                      max="100"
                      step="0.5"
                      value={humidity}
                      onChange={(e) => setHumidity(e.target.value)}
                    />
                  </div>
                  <div className="slider-box">
                    <label htmlFor="crop-rain">{t.crop.rainfall}: <strong>{rainfall} mm</strong></label>
                    <input
                      type="range"
                      min="0"
                      max="400"
                      step="2"
                      value={rainfall}
                      onChange={(e) => setRainfall(e.target.value)}
                      aria-label={t.crop.rainfall}
                    />
                    <input
                      id="crop-rain"
                      type="number"
                      min="0"
                      max="500"
                      step="1"
                      value={rainfall}
                      onChange={(e) => setRainfall(e.target.value)}
                    />
                  </div>
                </div>
              )}
            </>
          )}

          <button type="submit" className="btn btn-primary" disabled={loading}>
            {loading ? t.crop.loading : `🌾 ${t.crop.submit}`}
          </button>
        </form>

        {validationError && (
          <div className="alert alert-warning" role="alert">
            {validationError}
          </div>
        )}

        {result && !result.success && (
          <div className="alert alert-error" role="alert">
            {result.message}
          </div>
        )}
      </div>

      {cropData && (
        <section className="section" style={{ marginTop: "1.4rem" }}>
          <div
            className="alert alert-info"
            style={{ marginBottom: "0.75rem", fontWeight: 600 }}
          >
            📍 {t.crop.selectedLocation}{" "}
            <strong>
              {locationCity}
              {locationState ? `, ${getStateLabel(locationState, language)}` : ""}
            </strong>
          </div>

          {cropData.weather_note && (
            <div className="alert alert-warning" style={{ marginBottom: "1rem" }}>
              ℹ️ {cropData.weather_note}
            </div>
          )}

          <h2 style={{ color: "var(--brand)", margin: "0 0 0.85rem" }}>
            {t.crop.resultsTitle}
          </h2>

          <div className="grid-3" style={{ marginBottom: "1.1rem" }}>
            {topCandidates.map((cand, idx) => {
              const name =
                cand.crop_display ||
                (cand.crop
                  ? cand.crop.charAt(0).toUpperCase() + cand.crop.slice(1)
                  : "");
              const pct =
                typeof cand.probability_pct === "number"
                  ? cand.probability_pct.toFixed(2)
                  : (Number(cand.probability || 0) * 100).toFixed(2);
              return (
                <div
                  key={cand.crop || idx}
                  className={`card ${idx === 0 ? "crop-card" : "crop-card-alt"}`}
                >
                  <div className="crop-card-header">
                    <span className="crop-rank">
                      #{idx + 1} 🌱 {name}
                    </span>
                    <span className="prob-badge">{pct}%</span>
                  </div>
                  <span
                    className={`badge ${
                      cand.soil_suitable ? "badge-success" : "badge-warning"
                    }`}
                  >
                    {cand.soil_suitable ? `✓ ${t.crop.matchYes}` : t.crop.matchNo}
                  </span>

                  <div className="crop-meta-list">
                    {cand.ideal_season && (
                      <div>
                        <strong>{t.crop.idealSeasonLabel}:</strong> {cand.ideal_season}
                      </div>
                    )}
                    {cand.water_requirement && (
                      <div>
                        <strong>{t.crop.waterReqLabel}:</strong> {cand.water_requirement}
                      </div>
                    )}
                    {cand.yield_guidance && (
                      <div>
                        <strong>{t.crop.yieldTipLabel}:</strong> {cand.yield_guidance}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          <div className="grid-2">
            <div className="card">
              <h3 style={{ marginTop: 0, color: "var(--brand)" }}>
                🪨 {t.crop.soilTitle}
              </h3>
              <p style={{ margin: "0 0 0.4rem" }}>
                <strong>
                  {cropData.soil_type_display ||
                    getSoilLabel(cropData.soil_type, language)}
                </strong>
              </p>
              <p style={{ margin: "0 0 0.5rem" }}>{cropData.soil_note}</p>
              {Array.isArray(cropData.suitable_crops_for_soil) &&
                cropData.suitable_crops_for_soil.length > 0 && (
                  <p className="helper-text" style={{ margin: 0 }}>
                    <strong>{t.crop.typicalCrops}:</strong>{" "}
                    {cropData.suitable_crops_for_soil.join(", ")}
                  </p>
                )}
            </div>

            <div className="card">
              <h3 style={{ marginTop: 0, color: "var(--brand)" }}>
                🌤 {t.crop.weatherTitle}
              </h3>
              <div className="grid-metrics" style={{ margin: 0 }}>
                <div className="metric-box">
                  <div className="metric-label">{t.weather.metrics.city}</div>
                  <div className="metric-value" style={{ fontSize: "1.02rem" }}>
                    {locationCity}
                  </div>
                </div>
                <div className="metric-box">
                  <div className="metric-label">{t.crop.temperature}</div>
                  <div className="metric-value" style={{ fontSize: "1.15rem" }}>
                    {cropData.weather?.temperature}°C
                  </div>
                </div>
                <div className="metric-box">
                  <div className="metric-label">{t.crop.humidity}</div>
                  <div className="metric-value" style={{ fontSize: "1.15rem" }}>
                    {cropData.weather?.humidity}%
                  </div>
                </div>
                <div className="metric-box">
                  <div className="metric-label">{t.crop.rainfall}</div>
                  <div className="metric-value" style={{ fontSize: "1.15rem" }}>
                    {cropData.weather?.rainfall} mm
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>
      )}
    </>
  );
}
