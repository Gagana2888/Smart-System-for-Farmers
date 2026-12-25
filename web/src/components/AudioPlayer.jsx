import React, { useEffect, useRef } from "react";

export default function AudioPlayer({ audioUrl, t, autoPlay = true }) {
  const audioRef = useRef(null);

  useEffect(() => {
    if (!audioUrl || !autoPlay || !audioRef.current) return;
    audioRef.current.currentTime = 0;
    const playPromise = audioRef.current.play();
    if (playPromise && typeof playPromise.catch === "function") {
      playPromise.catch(() => {
        // Browser may block autoplay before user gesture; Replay button works.
      });
    }
  }, [audioUrl, autoPlay]);

  if (!audioUrl) return null;

  const handleReplay = () => {
    if (!audioRef.current) return;
    audioRef.current.currentTime = 0;
    audioRef.current.play().catch(() => {});
  };

  return (
    <div className="audio-box">
      <audio
        ref={audioRef}
        controls
        preload="auto"
        src={audioUrl}
        aria-label={t.common.audioLabel}
      />
      <button
        type="button"
        className="btn btn-secondary btn-sm"
        onClick={handleReplay}
      >
        🔊 {t.common.replayAudio}
      </button>
    </div>
  );
}
