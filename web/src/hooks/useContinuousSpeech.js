import { useCallback, useEffect, useRef, useState } from "react";
import { getSpeechCode } from "../i18n/translations";

/**
 * Continuous browser Web Speech API hook.
 * Keeps listening and appending transcripts across pauses until Stop is clicked.
 */
export function useContinuousSpeech({ language, onTranscript, onError }) {
  const [isListening, setIsListening] = useState(false);
  const [interimText, setInterimText] = useState("");
  const listeningRef = useRef(false);
  const recognitionRef = useRef(null);
  const onTranscriptRef = useRef(onTranscript);
  const onErrorRef = useRef(onError);
  const langRef = useRef(language);

  useEffect(() => {
    onTranscriptRef.current = onTranscript;
  }, [onTranscript]);

  useEffect(() => {
    onErrorRef.current = onError;
  }, [onError]);

  useEffect(() => {
    langRef.current = language;
  }, [language]);

  const stop = useCallback(() => {
    listeningRef.current = false;
    setIsListening(false);
    setInterimText("");
    if (recognitionRef.current) {
      try {
        recognitionRef.current.onend = null;
        recognitionRef.current.stop();
      } catch {
        // ignore stop errors
      }
      recognitionRef.current = null;
    }
  }, []);

  const startSession = useCallback(() => {
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      if (onErrorRef.current) onErrorRef.current("unsupported");
      listeningRef.current = false;
      setIsListening(false);
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = getSpeechCode(langRef.current);
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;

    recognition.onresult = (event) => {
      let finalChunk = "";
      let interimChunk = "";
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const res = event.results[i];
        const txt = res[0]?.transcript || "";
        if (res.isFinal) {
          finalChunk += txt;
        } else {
          interimChunk += txt;
        }
      }
      setInterimText(interimChunk.trim());
      if (finalChunk.trim() && onTranscriptRef.current) {
        onTranscriptRef.current(finalChunk.trim());
      }
    };

    recognition.onerror = (event) => {
      if (event.error === "no-speech" || event.error === "aborted") {
        // Keep listening across silence pauses
        return;
      }
      if (event.error === "not-allowed" || event.error === "service-not-allowed") {
        stop();
        if (onErrorRef.current) onErrorRef.current("permission");
        return;
      }
      if (onErrorRef.current) onErrorRef.current("error");
    };

    recognition.onend = () => {
      setInterimText("");
      if (listeningRef.current) {
        // Automatically restart so silence never stops continuous listening
        setTimeout(() => {
          if (listeningRef.current) {
            try {
              startSession();
            } catch {
              stop();
            }
          }
        }, 180);
      } else {
        setIsListening(false);
      }
    };

    recognitionRef.current = recognition;
    try {
      recognition.start();
    } catch {
      stop();
      if (onErrorRef.current) onErrorRef.current("error");
    }
  }, [stop]);

  const start = useCallback(() => {
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      if (onErrorRef.current) onErrorRef.current("unsupported");
      return false;
    }
    listeningRef.current = true;
    setIsListening(true);
    setInterimText("");
    startSession();
    return true;
  }, [startSession]);

  const toggle = useCallback(() => {
    if (listeningRef.current) {
      stop();
    } else {
      start();
    }
  }, [start, stop]);

  useEffect(() => () => stop(), [stop]);

  return { isListening, interimText, start, stop, toggle };
}
