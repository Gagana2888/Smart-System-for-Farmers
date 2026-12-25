import React, { useState } from "react";
import { Link } from "react-router-dom";

const FAQ_ITEMS = [
  {
    q: "How do I switch between the 17 supported languages?",
    a: "Use the language dropdown in the top navigation bar. UI labels switch immediately with zero API lag, covering English, Hindi, and all 15 languages from the Indian currency note reverse panel.",
  },
  {
    q: "Why does the microphone keep listening when I pause?",
    a: "Voice input uses continuous recognition so you can finish your full thought naturally. Click 'Stop Listening' whenever you are finished speaking.",
  },
  {
    q: "Can I type just a city name like 'Bengaluru' in Weather Assistant?",
    a: "Yes. Plain city names are automatically treated as weather queries without needing extra phrasing.",
  },
  {
    q: "Why do I see a notice about OPENWEATHER_API_KEY?",
    a: "Live weather and city-based crop weather require your personal OpenWeatherMap key in the root .env file (OPENWEATHER_API_KEY=your_key). You can still use Manual Climate Values in Crop Recommendation without an API key.",
  },
  {
    q: "Does Soil Type override the ML Crop Recommendation?",
    a: "No. Top-3 crop rankings come directly from the trained Random Forest model with probability percentages. Soil suitability is displayed as a separate advisory badge.",
  },
  {
    q: "How do I fix a busy or unavailable webcam in Kiosk mode?",
    a: "Close other apps using the camera (Zoom, Teams, video call browser tabs), verify Windows camera permissions are turned on, then click 'Start Camera' again.",
  },
];

export default function FaqPage({ t }) {
  const [openIndex, setOpenIndex] = useState(0);

  return (
    <>
      <div className="back-bar">
        <Link to="/" className="btn btn-secondary btn-sm">
          {t.common.backHome}
        </Link>
      </div>
      <section className="page-hero">
        <h1>❓ {t.footer.faq}</h1>
        <p>Quick answers to common questions about the platform.</p>
      </section>

      <div className="faq-list">
        {FAQ_ITEMS.map((item, idx) => {
          const isOpen = openIndex === idx;
          return (
            <div key={item.q} className="card faq-item">
              <button
                type="button"
                className="faq-question"
                aria-expanded={isOpen}
                onClick={() => setOpenIndex(isOpen ? -1 : idx)}
              >
                <span>{item.q}</span>
                <span aria-hidden="true">{isOpen ? "−" : "+"}</span>
              </button>
              {isOpen && <p className="faq-answer">{item.a}</p>}
            </div>
          );
        })}
      </div>
    </>
  );
}
