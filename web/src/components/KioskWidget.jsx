import React, { useEffect, useRef, useState } from "react";
import {
  getKioskStatus,
  getKioskWelcomeAudio,
  startKioskCamera,
  stopKioskCamera,
} from "../services/api";
import AudioPlayer from "./AudioPlayer";

export default function KioskWidget({ language, t, backendStatus }) {
  const [active, setActive] = useState(false);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState(null);
  const [frameTick, setFrameTick] = useState(0);
  const [welcomeUrl, setWelcomeUrl] = useState(null);
  const lastEventRef = useRef(null);

  useEffect(() => {
    if (!active) {
      lastEventRef.current = null;
      return undefined;
    }

    let cancelled = false;
    const poll = async () => {
      const data = await getKioskStatus();
      if (cancelled) return;
      setStatus(data);

      if (data?.camera_ready) {
        setFrameTick(Date.now());
      }

      if (typeof data?.greeting_event === "number") {
        if (lastEventRef.current === null) {
          lastEventRef.current = data.greeting_event;
        } else if (data.greeting_event > lastEventRef.current) {
          lastEventRef.current = data.greeting_event;
          const welcome = await getKioskWelcomeAudio(language);
          if (!cancelled && welcome?.audio_url) {
            setWelcomeUrl(welcome.audio_url);
          }
        }
      }
    };

    poll();
    const id = setInterval(poll, 1200);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [active, language]);

  const handleStart = async () => {
    setBusy(true);
    setWelcomeUrl(null);
    const res = await startKioskCamera();
    setStatus(res);
    if (!res?.backend_offline) {
      setActive(true);
    }
    setBusy(false);
  };

  const handleStop = async () => {
    setBusy(true);
    const res = await stopKioskCamera();
    setStatus(res);
    setActive(false);
    setFrameTick(0);
    setWelcomeUrl(null);
    setBusy(false);
  };

  let badgeClass = "badge-info";
  let badgeText = t.kiosk.stopped;
  if (backendStatus === "offline" || status?.backend_offline) {
    badgeClass = "badge-warning";
    badgeText = t.kiosk.offline;
  } else if (status?.camera_error) {
    badgeClass = "badge-warning";
    badgeText = status.camera_error;
  } else if (status?.person_present) {
    badgeClass = "badge-success";
    badgeText = t.kiosk.present;
  } else if (status?.confirming) {
    badgeClass = "badge-info";
    badgeText = t.kiosk.confirming;
  } else if (status?.camera_ready) {
    badgeClass = "badge-success";
    badgeText = t.kiosk.waiting;
  } else if (active) {
    badgeClass = "badge-info";
    badgeText = t.kiosk.starting;
  }

  const showTroubleshooting = Boolean(
    status?.camera_error || status?.backend_offline || backendStatus === "offline"
  );

  return (
    <div className="card">
      <div className="kiosk-bar">
        <div style={{ flex: 1, minWidth: "220px" }}>
          <strong style={{ color: "var(--brand)", fontSize: "1.05rem" }}>
            📷 {t.kiosk.title}
          </strong>
          <div style={{ marginTop: "0.45rem" }}>
            <span className={`badge ${badgeClass}`}>{badgeText}</span>
            {status?.camera_backend && status?.camera_ready && (
              <span className="helper-text" style={{ marginLeft: "0.6rem" }}>
                ({status.camera_backend})
              </span>
            )}
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "0.65rem", flexWrap: "wrap" }}>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={handleStart}
            disabled={busy || active}
          >
            ▶ {t.kiosk.start}
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={handleStop}
            disabled={busy || !active}
          >
            ■ {t.kiosk.stop}
          </button>
        </div>
      </div>

      {active && status?.camera_ready && frameTick > 0 && (
        <div className="kiosk-preview-wrap">
          <img
            className="kiosk-frame-large"
            src={`/api/kiosk/frame?t=${frameTick}`}
            alt="Live YOLO11n person detection stream"
          />
        </div>
      )}

      {showTroubleshooting && (
        <div className="alert alert-warning" style={{ marginTop: "0.9rem" }}>
          <strong>{t.kiosk.troubleshootTitle}</strong>
          <ul style={{ margin: "0.4rem 0 0", paddingLeft: "1.2rem" }}>
            {t.kiosk.troubleshootItems.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      )}

      {welcomeUrl && <AudioPlayer audioUrl={welcomeUrl} t={t} autoPlay />}
    </div>
  );
}
