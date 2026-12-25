import React, { useState } from "react";
import { Link } from "react-router-dom";

export default function ContactPage({ t }) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [topic, setTopic] = useState("General Support");
  const [message, setMessage] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!name.trim() || !email.trim() || !message.trim()) {
      setError("Please fill in your name, email address, and message.");
      return;
    }
    setError("");
    setSubmitted(true);
  };

  return (
    <>
      <div className="back-bar">
        <Link to="/" className="btn btn-secondary btn-sm">
          {t.common.backHome}
        </Link>
      </div>

      <section className="page-hero">
        <h1>📞 {t.footer.contact}</h1>
        <p>Reach out for technical help, farmer helpline contacts, or platform feedback.</p>
      </section>

      <div className="grid-2">
        <div className="card">
          <h2 style={{ color: "var(--brand)", marginTop: 0 }}>Send a Message</h2>
          {submitted ? (
            <div className="alert alert-success" role="status">
              <strong>Thank you, {name}!</strong> Your support message regarding{" "}
              <em>{topic}</em> has been recorded locally for review.
              <div style={{ marginTop: "0.8rem" }}>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => {
                    setSubmitted(false);
                    setName("");
                    setEmail("");
                    setMessage("");
                  }}
                >
                  Send Another Message
                </button>
              </div>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="contact-form">
              <div>
                <label htmlFor="contact-name">Your Name</label>
                <input
                  id="contact-name"
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Enter your full name"
                />
              </div>
              <div>
                <label htmlFor="contact-email">Email Address</label>
                <input
                  id="contact-email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="farmer@example.com"
                />
              </div>
              <div>
                <label htmlFor="contact-topic">Topic</label>
                <select
                  id="contact-topic"
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                >
                  <option>General Support</option>
                  <option>Weather / API Key Setup</option>
                  <option>Crop Recommendation Feedback</option>
                  <option>Government Schemes Correction</option>
                  <option>Camera / Kiosk Setup</option>
                </select>
              </div>
              <div>
                <label htmlFor="contact-msg">Message</label>
                <textarea
                  id="contact-msg"
                  rows={4}
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  placeholder="Describe how we can help..."
                />
              </div>

              {error && (
                <div className="alert alert-warning" role="alert">
                  {error}
                </div>
              )}

              <button type="submit" className="btn btn-primary">
                Submit Support Request
              </button>
            </form>
          )}
        </div>

        <div className="card">
          <h2 style={{ color: "var(--brand)", marginTop: 0 }}>Helplines & Support</h2>
          <div className="metric-box" style={{ marginBottom: "0.85rem" }}>
            <div className="metric-label">Kisan Call Centre (India, Toll-Free)</div>
            <div className="metric-value">1800-180-1551</div>
          </div>
          <div className="metric-box" style={{ marginBottom: "0.85rem" }}>
            <div className="metric-label">Email Support</div>
            <div className="metric-value" style={{ fontSize: "1.05rem" }}>
              support@smartfarmers.local
            </div>
          </div>
          <div className="metric-box">
            <div className="metric-label">Support Hours</div>
            <div className="metric-value" style={{ fontSize: "1.05rem" }}>
              Mon – Sat, 6:00 AM – 10:00 PM IST
            </div>
          </div>
          <p className="helper-text" style={{ marginTop: "0.9rem" }}>
            Official scheme portal:{" "}
            <a
              href="https://www.myscheme.gov.in/"
              target="_blank"
              rel="noopener noreferrer"
            >
              myscheme.gov.in
            </a>
          </p>
        </div>
      </div>
    </>
  );
}
