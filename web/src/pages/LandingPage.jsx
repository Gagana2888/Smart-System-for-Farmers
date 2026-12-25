import React, { Suspense, lazy, useEffect, useRef } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ArrowRight,
  Camera,
  ChevronDown,
  CloudRain,
  Mic,
  Sprout,
} from "lucide-react";

const FarmScene3D = lazy(() => import("../components/FarmScene3D"));

const panelMotion = {
  initial: { opacity: 0, y: 36 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, amount: 0.3 },
  transition: { duration: 0.65, ease: "easeOut" },
};

export default function LandingPage({ t, theme }) {
  const scrollProgressRef = useRef(0);

  useEffect(() => {
    const updateScroll = () => {
      const maxScroll = Math.max(
        1,
        document.documentElement.scrollHeight - window.innerHeight
      );
      scrollProgressRef.current = window.scrollY / maxScroll;
    };
    updateScroll();
    window.addEventListener("scroll", updateScroll, { passive: true });
    return () => window.removeEventListener("scroll", updateScroll);
  }, []);

  return (
    <div className="scroll-landing">
      <Suspense
        fallback={
          <div
            className={`farm-3d-fallback ${theme === "light" ? "fallback-day" : ""}`}
            aria-label={t.common.loading}
          >
            <div className="fallback-sun" />
            <div className="fallback-hill hill-back" />
            <div className="fallback-hill hill-mid" />
            <div className="fallback-hill hill-front" />
          </div>
        }
      >
        <FarmScene3D scrollProgressRef={scrollProgressRef} theme={theme} />
      </Suspense>

      <div className="landing-vignette" aria-hidden="true" />

      <div className="landing-story">
        {/* Hero */}
        <section className="story-beat story-hero">
          <motion.div
            className="glass-panel glass-hero"
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.75, ease: "easeOut" }}
          >
            <span className="glass-eyebrow">{t.landing.eyebrow}</span>
            <h1 className="glass-title">{t.brand}</h1>
            <p className="glass-desc">{t.landing.tagline}</p>
            <div className="hero-actions" style={{ justifyContent: "center" }}>
              <Link to="/system" className="btn btn-light btn-lg">
                {t.landing.enterSystem} <ArrowRight size={18} aria-hidden="true" />
              </Link>
            </div>
          </motion.div>

          <div className="scroll-cue" aria-hidden="true">
            <span>{t.landing.scrollCue}</span>
            <ChevronDown size={20} />
          </div>
        </section>

        {/* Scroll Beat 1 */}
        <section className="story-beat story-left">
          <motion.div className="glass-panel" {...panelMotion}>
            <div className="glass-icon">
              <Sprout size={26} aria-hidden="true" />
            </div>
            <span className="glass-eyebrow">{t.landing.beat1Eyebrow}</span>
            <h2>{t.landing.beat1Title}</h2>
            <p>{t.landing.beat1Desc}</p>
          </motion.div>
        </section>

        {/* Scroll Beat 2 */}
        <section className="story-beat story-right">
          <motion.div className="glass-panel" {...panelMotion}>
            <div className="glass-icon">
              <CloudRain size={26} aria-hidden="true" />
            </div>
            <span className="glass-eyebrow">{t.landing.beat2Eyebrow}</span>
            <h2>{t.landing.beat2Title}</h2>
            <p>{t.landing.beat2Desc}</p>
          </motion.div>
        </section>

        {/* Scroll Beat 3 */}
        <section className="story-beat story-left">
          <motion.div className="glass-panel" {...panelMotion}>
            <div className="glass-icon-row">
              <div className="glass-icon">
                <Camera size={24} aria-hidden="true" />
              </div>
              <div className="glass-icon">
                <Mic size={24} aria-hidden="true" />
              </div>
            </div>
            <span className="glass-eyebrow">{t.landing.beat3Eyebrow}</span>
            <h2>{t.landing.beat3Title}</h2>
            <p>{t.landing.beat3Desc}</p>
          </motion.div>
        </section>

        {/* Final CTA */}
        <section className="story-beat story-center">
          <motion.div className="glass-panel glass-hero" {...panelMotion}>
            <span className="glass-eyebrow">{t.landing.finalEyebrow}</span>
            <h2
              className="glass-title"
              style={{ fontSize: "clamp(1.7rem, 3.4vw, 2.5rem)" }}
            >
              {t.landing.finalTitle}
            </h2>
            <p className="glass-desc">{t.landing.finalDesc}</p>
            <div className="hero-actions" style={{ justifyContent: "center" }}>
              <Link to="/system" className="btn btn-light btn-lg">
                {t.landing.enterSystem} <ArrowRight size={18} aria-hidden="true" />
              </Link>
            </div>
          </motion.div>
        </section>
      </div>

      {/* Subtle single-line lightweight legal footer only on Landing Page */}
      <footer className="landing-minimal-footer">
        <Link to="/privacy">{t.footer.privacy}</Link>
        <span aria-hidden="true">·</span>
        <Link to="/terms">{t.footer.terms}</Link>
        <span aria-hidden="true">·</span>
        <Link to="/faq">{t.footer.faq}</Link>
        <span aria-hidden="true">·</span>
        <Link to="/contact">{t.footer.contact}</Link>
      </footer>
    </div>
  );
}
