import React, { useState } from "react";

export function OwnerLoginView({ apiBase, onLoginSuccess }) {
  const [username, setUsername] = useState("owner");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setErrorMsg("");
    try {
      const res = await fetch(`${apiBase}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: username.trim(), password }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || "Invalid username or password.");
      }
      onLoginSuccess(data.access_token, data.owner);
    } catch (err) {
      setErrorMsg(err.message || "Could not sign in. Ensure FastAPI is running on port 8000.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="login-wrap">
      <section className="card login-card">
        <div className="bulletin-head">
          <h2 style={{ margin: 0 }}>Store Owner Sign-In</h2>
          <span className="badge badge-sim">SIMULATED PROTOTYPE</span>
        </div>
        <p className="subtitle" style={{ marginBottom: "14px" }}>
          Passwords are stored as salted <code>scrypt</code> hashes in SQLite (never plain text).
        </p>

        {errorMsg && <div className="error-box">{errorMsg}</div>}

        <form onSubmit={handleSubmit} className="login-form">
          <div className="filter-group">
            <label htmlFor="owner-username">Username</label>
            <input
              id="owner-username"
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              required
            />
          </div>
          <div className="filter-group">
            <label htmlFor="owner-password">Password</label>
            <input
              id="owner-password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              placeholder="Enter password"
              required
            />
          </div>
          <button className="btn-primary" type="submit" disabled={submitting}>
            {submitting ? "Signing in..." : "Sign In"}
          </button>
        </form>

        <div className="demo-hint">
          <strong>Seeded demo credentials:</strong> username <code>owner</code> / password{" "}
          <code>owner123</code>{" "}
          <button
            type="button"
            className="btn-link"
            onClick={() => {
              setUsername("owner");
              setPassword("owner123");
            }}
          >
            Fill demo credentials
          </button>
        </div>
      </section>
    </div>
  );
}
