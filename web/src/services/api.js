async function requestJson(path, options = {}, timeoutMs = 12000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(path, {
      ...options,
      signal: controller.signal,
      headers: {
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...(options.headers || {}),
      },
    });

    if (response.status === 204) {
      return { success: true, empty: true };
    }

    const rawText = await response.text();
    let data = null;
    try {
      data = rawText ? JSON.parse(rawText) : {};
    } catch {
      const snippet = rawText.trim().slice(0, 200);
      return {
        success: false,
        message: snippet
          ? `Backend returned HTTP ${response.status}: ${snippet}`
          : `Backend returned HTTP ${response.status} (non-JSON response).`,
      };
    }

    if (!response.ok) {
      let detail =
        data?.detail || data?.error || data?.message || `HTTP ${response.status}`;
      if (Array.isArray(data?.errors) && data.errors.length > 0) {
        detail = `${detail} (${data.errors[0]})`;
      }
      return { success: false, message: `Backend error: ${detail}` };
    }

    return data;
  } catch (err) {
    if (err.name === "AbortError") {
      return {
        success: false,
        timeout: true,
        message:
          "Request timed out. Please confirm the backend server is running on port 8000 and try again.",
      };
    }
    return {
      success: false,
      backend_offline: true,
      message:
        "Cannot reach the backend server on port 8000. Run start_app.ps1 or: py -m uvicorn backend.main:app --reload --port 8000",
    };
  } finally {
    clearTimeout(timer);
  }
}

export async function checkBackendHealth(timeoutMs = 2000) {
  const res = await requestJson("/health", { method: "GET" }, timeoutMs);
  return res?.status === "ok";
}

export function queryWeather(query, language) {
  return requestJson("/api/weather/query", {
    method: "POST",
    body: JSON.stringify({ query, language, include_audio: false }),
  });
}

export function recommendCrop(payload) {
  return requestJson(
    "/api/crop/recommend",
    {
      method: "POST",
      body: JSON.stringify({ ...payload, include_audio: false }),
    },
    15000
  );
}

export function listSchemes(language) {
  const params = new URLSearchParams({ language });
  return requestJson(`/api/schemes?${params.toString()}`, { method: "GET" });
}

export function searchScheme(query, language) {
  return requestJson("/api/schemes/search", {
    method: "POST",
    body: JSON.stringify({ query, language, include_audio: true }),
  });
}

export function askAdvisory(query, language) {
  return requestJson("/api/advisory", {
    method: "POST",
    body: JSON.stringify({ query, language, include_audio: false }),
  });
}

export function getQueryHistory(limit = 6) {
  return requestJson(`/api/advisory/history?limit=${encodeURIComponent(limit)}`, {
    method: "GET",
  });
}

export function getKioskStatus() {
  return requestJson("/api/kiosk/status", { method: "GET" }, 2500);
}

export function startKioskCamera() {
  return requestJson("/api/kiosk/start", { method: "POST" }, 10000);
}

export function stopKioskCamera() {
  return requestJson("/api/kiosk/stop", { method: "POST" }, 5000);
}

export function getKioskWelcomeAudio(language) {
  const params = new URLSearchParams({ language });
  return requestJson(
    `/api/kiosk/welcome-audio?${params.toString()}`,
    { method: "POST" },
    6000
  );
}

export function getCameraGreetingAudio(language) {
  const params = new URLSearchParams({ language });
  return requestJson(
    `/api/kiosk/greeting-audio?${params.toString()}`,
    { method: "POST" },
    15000
  );
}

export function detectKioskPerson(image_base64) {
  return requestJson(
    "/api/kiosk/detect-frame",
    {
      method: "POST",
      body: JSON.stringify({ image_base64, query: "", include_audio: false }),
    },
    6000
  );
}

export function analyzeCropVision({ image_base64, query, language }) {
  return requestJson(
    "/api/vision/analyze",
    {
      method: "POST",
      body: JSON.stringify({
        image_base64: image_base64 || "",
        query: query || "",
        language: language || "English",
        include_audio: true,
      }),
    },
    25000
  );
}
