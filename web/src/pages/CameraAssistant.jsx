import React, { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowLeft,
  Camera,
  CameraOff,
  Mic,
  MicOff,
  ScanLine,
  Sparkles,
  UserCheck,
} from "lucide-react";
import AudioPlayer from "../components/AudioPlayer";
import { useContinuousSpeech } from "../hooks/useContinuousSpeech";
import { getSpeechCode } from "../i18n/translations";
import {
  analyzeCropVision,
  detectKioskPerson,
  getCameraGreetingAudio,
  getKioskStatus,
  startKioskCamera,
  stopKioskCamera,
} from "../services/api";

const GREETING_COOLDOWN_MS = 15000;

export default function CameraAssistant({ language, t }) {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);
  const prevPersonRef = useRef(false);
  const lastGreetedAtRef = useRef(0);

  const [camMode, setCamMode] = useState("idle"); // idle | browser | backend | error
  const [camError, setCamError] = useState("");
  const [backendFrameTick, setBackendFrameTick] = useState(0);
  const [backendKioskStatus, setBackendKioskStatus] = useState(null);

  const [personDetected, setPersonDetected] = useState(false);
  const [greetingActive, setGreetingActive] = useState(false);
  const [welcomeAudioUrl, setWelcomeAudioUrl] = useState("");

  const [transcript, setTranscript] = useState("");
  const [voiceError, setVoiceError] = useState("");
  const [snapshotPreview, setSnapshotPreview] = useState("");
  const [analyzing, setAnalyzing] = useState(false);
  const [analysis, setAnalysis] = useState(null);
  const [apiError, setApiError] = useState("");

  const playNeuralGreeting = useCallback(async () => {
    const now = Date.now();
    if (now - lastGreetedAtRef.current < GREETING_COOLDOWN_MS) {
      return;
    }
    lastGreetedAtRef.current = now;

    setGreetingActive(true);
    setTimeout(() => setGreetingActive(false), 6000);

    // Primary: natural Indian neural AI voice via backend edge-tts
    const res = await getCameraGreetingAudio(language);
    if (res?.audio_url) {
      const sep = res.audio_url.includes("?") ? "&" : "?";
      setWelcomeAudioUrl(`${res.audio_url}${sep}v=${Date.now()}`);
      return;
    }

    // Fallback only if backend neural TTS is offline/unreachable
    const text = t.camera.helloGreeting;
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      try {
        window.speechSynthesis.cancel();
        const utter = new SpeechSynthesisUtterance(text);
        utter.lang = getSpeechCode(language);
        const targetPrefix = utter.lang.split("-")[0];
        const voices = window.speechSynthesis.getVoices();
        const match = voices.find((v) =>
          v.lang.toLowerCase().startsWith(targetPrefix.toLowerCase())
        );
        if (match) utter.voice = match;
        window.speechSynthesis.speak(utter);
      } catch {
        // ignore speech synthesis fallback failure
      }
    }
  }, [language, t.camera.helloGreeting]);

  const stopBrowserStream = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((tr) => tr.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }, []);

  const stopAllCameras = useCallback(async () => {
    stopBrowserStream();
    if (camMode === "backend") {
      await stopKioskCamera();
    }
    setCamMode("idle");
    setCamError("");
    setBackendFrameTick(0);
    setPersonDetected(false);
    setGreetingActive(false);
    prevPersonRef.current = false;
  }, [camMode, stopBrowserStream]);

  useEffect(() => () => stopBrowserStream(), [stopBrowserStream]);

  const captureSnapshotBase64 = useCallback(async () => {
    if (camMode === "browser" && videoRef.current && canvasRef.current) {
      const video = videoRef.current;
      if (!video.videoWidth) return "";
      const canvas = canvasRef.current;
      canvas.width = video.videoWidth || 640;
      canvas.height = video.videoHeight || 480;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
      return canvas.toDataURL("image/jpeg", 0.78);
    }
    if (camMode === "backend") {
      try {
        const resp = await fetch(`/api/kiosk/frame?t=${Date.now()}`);
        if (!resp.ok || resp.status === 204) return "";
        const blob = await resp.blob();
        return await new Promise((resolve) => {
          const reader = new FileReader();
          reader.onloadend = () => resolve(String(reader.result || ""));
          reader.readAsDataURL(blob);
        });
      } catch {
        return "";
      }
    }
    return "";
  }, [camMode]);

  // Auto-detect person entering camera with NO crop visible & speak edge-tts greeting (15s cooldown)
  useEffect(() => {
    if (camMode !== "browser" && camMode !== "backend") return undefined;

    let active = true;
    const intervalMs = camMode === "backend" ? 1200 : 2500;

    const tick = async () => {
      if (camMode === "backend") {
        const st = await getKioskStatus();
        if (!active) return;
        setBackendKioskStatus(st);
        if (st?.camera_ready) setBackendFrameTick(Date.now());

        const isNow = Boolean(st?.person_detected || st?.person_present);
        const hasCrop = Boolean(st?.crop_detected);
        const entered = !prevPersonRef.current && isNow;
        prevPersonRef.current = isNow;
        setPersonDetected(isNow);

        if (isNow && !hasCrop && (st?.should_greet || entered)) {
          playNeuralGreeting();
        }
      } else if (camMode === "browser") {
        const snap = await captureSnapshotBase64();
        if (!active || !snap) return;
        const det = await detectKioskPerson(snap);
        if (!active) return;

        const isNow = Boolean(det?.person_detected || det?.person_present);
        const hasCrop = Boolean(det?.crop_detected);
        const entered = !prevPersonRef.current && isNow;
        prevPersonRef.current = isNow;
        setPersonDetected(isNow);

        if (isNow && !hasCrop && (det?.should_greet || entered)) {
          playNeuralGreeting();
        }
      }
    };

    const id = setInterval(tick, intervalMs);
    return () => {
      active = false;
      clearInterval(id);
    };
  }, [camMode, captureSnapshotBase64, playNeuralGreeting]);

  const startCamera = async () => {
    setCamError("");
    prevPersonRef.current = false;
    setPersonDetected(false);

    if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: "environment", width: 640, height: 480 },
          audio: false,
        });
        streamRef.current = stream;
        setCamMode("browser");
        setTimeout(() => {
          if (videoRef.current) {
            videoRef.current.srcObject = stream;
            videoRef.current.play().catch(() => {});
          }
        }, 50);
        return;
      } catch {
        // Gracefully fall back to backend YOLO feed
      }
    }

    const res = await startKioskCamera();
    if (!res?.backend_offline && !res?.camera_error) {
      setBackendKioskStatus(res);
      setCamMode("backend");
      setCamError(t.camera.browserFallbackWarn);
    } else {
      setCamMode("error");
      setCamError(res?.camera_error || t.camera.unavailableWarn);
    }
  };

  const appendTranscript = useCallback((chunk) => {
    setTranscript((prev) => (prev ? `${prev} ${chunk}` : chunk));
    setVoiceError("");
  }, []);

  const handleVoiceError = useCallback(
    (code) => {
      if (code === "unsupported") setVoiceError(t.camera.micUnsupported);
      else setVoiceError(t.camera.micError);
    },
    [t]
  );

  const speech = useContinuousSpeech({
    language,
    onTranscript: appendTranscript,
    onError: handleVoiceError,
  });

  const runAnalysis = async (queryText) => {
    setApiError("");
    setAnalyzing(true);
    setAnalysis(null);

    const imgData = await captureSnapshotBase64();
    if (imgData) setSnapshotPreview(imgData);

    const cleanQuery = (queryText || "").trim();
    if (!imgData && !cleanQuery) {
      setAnalyzing(false);
      setApiError(t.camera.needInputError);
      return;
    }

    const res = await analyzeCropVision({
      image_base64: imgData,
      query: cleanQuery,
      language,
    });

    if (!res?.success) {
      setApiError(res?.message || "Unable to analyze snapshot.");
    } else {
      setAnalysis(res);
    }
    setAnalyzing(false);
  };

  const handleStopAndAnalyze = () => {
    speech.stop();
    const combined = [transcript, speech.interimText].filter(Boolean).join(" ").trim();
    setTranscript(combined);
    runAnalysis(combined);
  };

  const health = analysis?.leaf_health;

  return (
    <>
      <div className="back-bar">
        <Link to="/system" className="btn btn-secondary btn-sm">
          <ArrowLeft size={16} aria-hidden="true" /> {t.common.backSystem.replace(/^←\s*/, "")}
        </Link>
      </div>

      <section className="page-hero">
        <h1>📷 {t.camera.title}</h1>
        <p>
          {t.camera.descPrefix} <strong>{language}</strong>
          {t.camera.descSuffix}
        </p>
      </section>

      <div className="grid-2" style={{ alignItems: "start" }}>
        {/* Left: Live Camera & Snapshot Controls */}
        <div className="card">
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: "0.6rem",
              flexWrap: "wrap",
              marginBottom: "0.85rem",
            }}
          >
            <h2 style={{ color: "var(--brand)", margin: 0, fontSize: "1.15rem" }}>
              {t.camera.liveFeedTitle}
            </h2>
            <div style={{ display: "flex", gap: "0.5rem" }}>
              {camMode === "idle" || camMode === "error" ? (
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  onClick={startCamera}
                >
                  <Camera size={16} aria-hidden="true" /> {t.camera.startCamera}
                </button>
              ) : (
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={stopAllCameras}
                >
                  <CameraOff size={16} aria-hidden="true" /> {t.camera.stopCamera}
                </button>
              )}
            </div>
          </div>

          {(greetingActive || personDetected) && (
            <div className="person-greet-pill" role="status">
              <UserCheck size={16} aria-hidden="true" />
              <span>{t.camera.personDetectedPill}</span>
            </div>
          )}

          <div className="camera-stage">
            {camMode === "browser" && (
              <video ref={videoRef} playsInline muted autoPlay className="camera-media" />
            )}
            {camMode === "backend" && backendFrameTick > 0 && (
              <img
                src={`/api/kiosk/frame?t=${backendFrameTick}`}
                alt={t.camera.liveFeedTitle}
                className="camera-media"
              />
            )}
            {camMode === "backend" && backendFrameTick === 0 && (
              <div className="camera-placeholder">
                <ScanLine size={36} aria-hidden="true" />
                <span>{backendKioskStatus?.camera_error || t.camera.loadingFeed}</span>
              </div>
            )}
            {(camMode === "idle" || camMode === "error") && (
              <div className="camera-placeholder">
                <Camera size={40} aria-hidden="true" />
                <span>{t.camera.placeholderText}</span>
              </div>
            )}
          </div>
          <canvas ref={canvasRef} style={{ display: "none" }} />

          {camError && (
            <div className="alert alert-warning" style={{ marginTop: "0.75rem" }}>
              {camError}
            </div>
          )}

          {welcomeAudioUrl && (
            <AudioPlayer audioUrl={welcomeAudioUrl} t={t} autoPlay />
          )}

          {snapshotPreview && (
            <div style={{ marginTop: "0.9rem" }}>
              <div className="helper-text" style={{ marginBottom: "0.35rem" }}>
                <strong>{t.camera.lastSnapshot}</strong>
              </div>
              <img
                src={snapshotPreview}
                alt={t.camera.snapshotLabel}
                className="kiosk-frame"
                style={{ width: "180px", height: "auto" }}
              />
            </div>
          )}
        </div>

        {/* Right: Continuous Voice Input + Analysis Trigger */}
        <div className="card">
          <h2 style={{ color: "var(--brand)", margin: "0 0 0.75rem", fontSize: "1.15rem" }}>
            {t.camera.voiceSectionTitle} ({language})
          </h2>

          <label htmlFor="vision-query">{t.camera.questionLabel}</label>
          <textarea
            id="vision-query"
            rows={4}
            value={transcript}
            onChange={(e) => setTranscript(e.target.value)}
            placeholder={t.camera.questionPlaceholder}
          />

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

          <div
            style={{
              display: "flex",
              gap: "0.65rem",
              flexWrap: "wrap",
              marginTop: "0.95rem",
            }}
          >
            {!speech.isListening ? (
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => {
                  setVoiceError("");
                  speech.start();
                }}
                disabled={analyzing}
              >
                <Mic size={17} aria-hidden="true" /> {t.common.speak}
              </button>
            ) : (
              <button
                type="button"
                className="btn btn-mic-active"
                onClick={handleStopAndAnalyze}
              >
                <MicOff size={17} aria-hidden="true" /> {t.camera.stopAndAnalyze}
              </button>
            )}

            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => runAnalysis(transcript)}
              disabled={analyzing || speech.isListening}
            >
              <Sparkles size={16} aria-hidden="true" />{" "}
              {analyzing ? t.camera.analyzing : t.camera.captureAndAnalyze}
            </button>
          </div>

          {apiError && (
            <div className="alert alert-error" role="alert">
              {apiError}
            </div>
          )}
        </div>
      </div>

      {/* Results: Strict crop gate vs verified plant analysis */}
      {analysis && analysis.crop_detected === false && (
        <section className="section" style={{ marginTop: "1.4rem" }}>
          <div className="card">
            <div className="alert alert-warning" role="status" style={{ marginTop: 0 }}>
              <strong>{t.camera.noCropTitle}:</strong>{" "}
              {analysis.message || t.camera.noCropNotice}
            </div>
            <AudioPlayer audioUrl={analysis.audio_url} t={t} autoPlay />
            {Array.isArray(analysis.detected_objects) &&
              analysis.detected_objects.length > 0 && (
                <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginTop: "0.65rem" }}>
                  <span className="helper-text" style={{ margin: 0 }}>
                    <strong>{t.camera.detectedObjects}</strong>
                  </span>
                  {analysis.detected_objects.map((obj) => (
                    <span key={obj} className="badge badge-info">
                      {obj}
                    </span>
                  ))}
                </div>
              )}
          </div>
        </section>
      )}

      {analysis && analysis.crop_detected !== false && (
        <section className="section" style={{ marginTop: "1.4rem" }}>
          <div className="grid-2" style={{ marginBottom: "1rem" }}>
            <div className="card">
              <div className="metric-label">{t.camera.youAsked} ({analysis.language})</div>
              <p style={{ margin: "0.45rem 0 0", fontSize: "1.02rem", fontWeight: 600 }}>
                {analysis.query_original || `[${t.camera.snapshotLabel}]`}
              </p>
              <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginTop: "0.75rem" }}>
                {typeof analysis.confidence === "number" && analysis.confidence > 0 && (
                  <span className="badge badge-success">
                    {t.camera.confidenceLabel}: {analysis.confidence}%
                  </span>
                )}
                <span className="badge badge-info">
                  {analysis.analysis_source_label || t.camera.sourceHeuristics}
                </span>
              </div>
            </div>

            {health && (
              <div className="card">
                <div className="metric-label" style={{ marginBottom: "0.5rem" }}>
                  {t.camera.leafHealthTitle} ({health.condition.replaceAll("_", " ")})
                </div>
                <div className="health-bar-row">
                  <span>{t.camera.healthyGreen}</span>
                  <div className="health-track">
                    <div
                      className="health-fill fill-green"
                      style={{ width: `${Math.min(100, health.healthy_green_pct)}%` }}
                    />
                  </div>
                  <strong>{health.healthy_green_pct}%</strong>
                </div>
                <div className="health-bar-row">
                  <span>{t.camera.yellowStress}</span>
                  <div className="health-track">
                    <div
                      className="health-fill fill-yellow"
                      style={{ width: `${Math.min(100, health.yellow_stress_pct)}%` }}
                    />
                  </div>
                  <strong>{health.yellow_stress_pct}%</strong>
                </div>
                <div className="health-bar-row">
                  <span>{t.camera.brownSpots}</span>
                  <div className="health-track">
                    <div
                      className="health-fill fill-brown"
                      style={{ width: `${Math.min(100, health.brown_spots_pct)}%` }}
                    />
                  </div>
                  <strong>{health.brown_spots_pct}%</strong>
                </div>
              </div>
            )}
          </div>

          {Array.isArray(analysis.detected_objects) &&
            analysis.detected_objects.length > 0 && (
              <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "0.9rem" }}>
                <span className="helper-text" style={{ margin: 0 }}>
                  <strong>{t.camera.detectedObjects}</strong>
                </span>
                {analysis.detected_objects.map((obj) => (
                  <span key={obj} className="badge badge-info">
                    {obj}
                  </span>
                ))}
              </div>
            )}

          <div className="card">
            <h3 style={{ marginTop: 0, color: "var(--brand)" }}>
              🌿 {t.camera.adviceHeading} ({analysis.language})
            </h3>
            <div className="alert alert-success" style={{ marginTop: "0.4rem" }}>
              {analysis.advice_translated}
            </div>
            <AudioPlayer audioUrl={analysis.audio_url} t={t} autoPlay />
          </div>
        </section>
      )}
    </>
  );
}
