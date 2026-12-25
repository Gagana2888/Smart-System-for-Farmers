import React, { Suspense, lazy, useEffect, useRef } from "react";
import { Link } from "react-router-dom";
import {
  motion,
  useMotionValueEvent,
  useScroll,
  useTransform,
} from "framer-motion";
import {
  ArrowRight,
  ChevronDown,
  CloudRain,
  Sun,
  Wheat,
} from "lucide-react";

const FarmScene3D = lazy(() => import("../components/FarmScene3D"));

const cardMotion = {
  initial: { opacity: 0, y: 28 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, amount: 0.35 },
  transition: { duration: 0.6, ease: "easeOut" },
};

export default function LandingPage({ t }) {
  const containerRef = useRef(null);
  const scrollProgressRef = useRef(0);

  const { scrollYProgress } = useScroll({
    target: containerRef,
    offset: ["start start", "end end"],
  });

  const progressScaleX = useTransform(scrollYProgress, [0, 1], [0.02, 1]);
  const scrollCueOpacity = useTransform(scrollYProgress, [0, 0.1], [1, 0]);

  useEffect(() => {
    scrollProgressRef.current = scrollYProgress.get();
  }, [scrollYProgress]);

  useMotionValueEvent(scrollYProgress, "change", (latest) => {
    scrollProgressRef.current = latest;
  });

  return (
    <div ref={containerRef} className="scroll-landing">
      {/* Slim 3px scroll progress bar along top edge */}
      <motion.div
        className="top-scroll-progress"
        style={{ scaleX: progressScaleX }}
        aria-hidden="true"
      />

      <Suspense
        fallback={
          <div
            className="farm-3d-fallback fallback-day"
            aria-label={t.common.loading}
          >
            <div className="fallback-sun" />
            <div className="fallback-hill hill-back" />
            <div className="fallback-hill hill-mid" />
            <div className="fallback-hill hill-front" />
          </div>
        }
      >
        <FarmScene3D scrollProgressRef={scrollProgressRef} />
      </Suspense>

      <div className="landing-vignette" aria-hidden="true" />

      <div className="landing-story">
        {/* Stage 1 (scroll 0.0–0.25): Tight close-up on dry cracked land & small sprout */}
        <section className="story-beat story-left">
          <motion.div
            className="glass-panel"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7, ease: "easeOut" }}
          >
            <span className="glass-eyebrow">{t.landing.eyebrow}</span>
            <h1 className="glass-title">{t.brand}</h1>
            <p className="glass-desc">{t.landing.tagline}</p>

            <motion.div
              className="scroll-cue-pill"
              style={{ opacity: scrollCueOpacity }}
              aria-hidden="true"
            >
              <span>{t.landing.scrollCue}</span>
              <ChevronDown size={17} />
            </motion.div>
          </motion.div>
        </section>

        {/* Stage 2 (scroll 0.25–0.55): Clearly visible falling rain & darkening moist soil */}
        <section className="story-beat story-right">
          <motion.div className="glass-panel" {...cardMotion}>
            <div className="glass-icon">
              <CloudRain size={24} aria-hidden="true" />
            </div>
            <span className="glass-eyebrow">{t.landing.stage2Eyebrow}</span>
            <h2>{t.landing.stage2Title}</h2>
            <p>{t.landing.stage2Desc}</p>
          </motion.div>
        </section>

        {/* Stage 3 (scroll 0.55–0.85): Rain clears, warm sun & zoom-out across spreading crops */}
        <section className="story-beat story-left">
          <motion.div className="glass-panel" {...cardMotion}>
            <div className="glass-icon">
              <Sun size={24} aria-hidden="true" />
            </div>
            <span className="glass-eyebrow">{t.landing.stage3Eyebrow}</span>
            <h2>{t.landing.stage3Title}</h2>
            <p>{t.landing.stage3Desc}</p>
          </motion.div>
        </section>

        {/* Stage 4 (scroll 0.85–1.0): Full panoramic lush farmland + Enter Smart System */}
        <section className="story-beat story-right">
          <motion.div className="glass-panel" {...cardMotion}>
            <div className="glass-icon">
              <Wheat size={24} aria-hidden="true" />
            </div>
            <span className="glass-eyebrow">{t.landing.finalEyebrow}</span>
            <h2>{t.landing.finalTitle}</h2>
            <p>{t.landing.finalDesc}</p>
            <div className="hero-actions">
              <Link to="/system" className="btn btn-landing-cta btn-lg">
                {t.landing.enterSystem} <ArrowRight size={18} aria-hidden="true" />
              </Link>
            </div>
          </motion.div>
        </section>
      </div>

      {/* Minimal single-line frosted legal footer ONLY on Landing Page */}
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
