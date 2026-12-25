import React, { useEffect, useState } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import AutoTutorial from "./components/AutoTutorial";
import LoadingScreen from "./components/LoadingScreen";
import Navbar from "./components/Navbar";
import { getTranslations } from "./i18n/translations";
import AdvisoryPage from "./pages/AdvisoryPage";
import CameraAssistant from "./pages/CameraAssistant";
import ContactPage from "./pages/ContactPage";
import CropPage from "./pages/CropPage";
import FaqPage from "./pages/FaqPage";
import LandingPage from "./pages/LandingPage";
import NotFoundPage from "./pages/NotFoundPage";
import PrivacyPage from "./pages/PrivacyPage";
import SchemesPage from "./pages/SchemesPage";
import SystemHubPage from "./pages/SystemHubPage";
import TermsPage from "./pages/TermsPage";
import TutorialPage from "./pages/TutorialPage";
import WeatherPage from "./pages/WeatherPage";

export default function App() {
  const location = useLocation();
  const isLanding = location.pathname === "/";

  const [language, setLanguage] = useState(
    () => localStorage.getItem("ssf_language") || "English"
  );
  const [theme, setTheme] = useState(
    () => localStorage.getItem("ssf_theme") || "light"
  );
  const [showSplash, setShowSplash] = useState(true);
  const [routeLoading, setRouteLoading] = useState(false);
  const [showTutorial, setShowTutorial] = useState(false);

  const t = getTranslations(language);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem("ssf_theme", theme);
    } catch {
      // ignore storage errors
    }
  }, [theme]);

  const handleLanguageChange = (nextLang) => {
    setLanguage(nextLang);
    try {
      localStorage.setItem("ssf_language", nextLang);
    } catch {
      // ignore storage errors
    }
  };

  const toggleTheme = () => {
    setTheme((prev) => (prev === "dark" ? "light" : "dark"));
  };

  useEffect(() => {
    const id = setTimeout(() => {
      setShowSplash(false);
      try {
        if (!localStorage.getItem("ssf_tutorial_seen")) {
          setShowTutorial(true);
        }
      } catch {
        // ignore storage restrictions
      }
    }, 500);
    return () => clearTimeout(id);
  }, []);

  useEffect(() => {
    setRouteLoading(true);
    window.scrollTo({ top: 0, behavior: "instant" });
    const id = setTimeout(() => setRouteLoading(false), 180);
    return () => clearTimeout(id);
  }, [location.pathname]);

  if (showSplash) {
    return <LoadingScreen t={t} />;
  }

  return (
    <div className={`app-shell ${isLanding ? "app-shell-landing" : ""}`}>
      {routeLoading && <div className="route-progress" aria-hidden="true" />}

      <Navbar
        language={language}
        onLanguageChange={handleLanguageChange}
        theme={theme}
        onThemeToggle={toggleTheme}
        t={t}
        minimal={isLanding}
      />

      {showTutorial && (
        <AutoTutorial t={t} onClose={() => setShowTutorial(false)} />
      )}

      <main className={isLanding ? "landing-main" : "main-content"}>
        <Routes>
          <Route path="/" element={<LandingPage t={t} theme={theme} />} />
          <Route path="/system" element={<SystemHubPage t={t} />} />
          <Route path="/services" element={<Navigate to="/system" replace />} />
          <Route path="/tutorial" element={<TutorialPage t={t} />} />
          <Route
            path="/camera"
            element={<CameraAssistant language={language} t={t} />}
          />
          <Route
            path="/weather"
            element={<WeatherPage language={language} t={t} />}
          />
          <Route
            path="/crop"
            element={<CropPage language={language} t={t} />}
          />
          <Route
            path="/schemes"
            element={<SchemesPage language={language} t={t} />}
          />
          <Route
            path="/advisory"
            element={<AdvisoryPage language={language} t={t} />}
          />
          <Route path="/privacy" element={<PrivacyPage t={t} />} />
          <Route path="/terms" element={<TermsPage t={t} />} />
          <Route path="/faq" element={<FaqPage t={t} />} />
          <Route path="/contact" element={<ContactPage t={t} />} />
          <Route path="*" element={<NotFoundPage t={t} />} />
        </Routes>
      </main>
    </div>
  );
}
