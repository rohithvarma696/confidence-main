import { useState } from "react";

import { login, register } from "../api/client";
import type { TokenResponse } from "../types";

type AuthPanelProps = {
  onAuthenticated: (payload: TokenResponse) => void;
};

export function AuthPanel({ onAuthenticated }: AuthPanelProps) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const handleSubmit = async () => {
    try {
      setBusy(true);
      setError(null);
      if (mode === "register") {
        await register({ email, password, full_name: fullName });
      }
      const payload = await login({ email, password });
      onAuthenticated(payload);
    } catch (authError) {
      setError(authError instanceof Error ? authError.message : "Authentication failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="panel auth-panel">
      <div className="eyebrow">Secure access</div>
      <h2>Sign in to review recorded speeches</h2>
      <p className="muted">
        Create an account once, then upload mobile-shot presentation videos and track scored feedback in one place.
      </p>

      <div className="segmented-control">
        <button className={mode === "login" ? "active" : ""} onClick={() => setMode("login")} type="button">
          Login
        </button>
        <button className={mode === "register" ? "active" : ""} onClick={() => setMode("register")} type="button">
          Register
        </button>
      </div>

      <div className="form-grid">
        {mode === "register" ? (
          <label>
            Full name
            <input value={fullName} onChange={(event) => setFullName(event.target.value)} placeholder="Rohith" />
          </label>
        ) : null}
        <label>
          Email
          <input
            autoComplete="email"
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="speaker@example.com"
          />
        </label>
        <label>
          Password
          <input
            autoComplete={mode === "login" ? "current-password" : "new-password"}
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            placeholder="********"
          />
        </label>
      </div>

      {error ? <p className="status error">{error}</p> : null}
      <button className="primary-button" disabled={busy || !email || !password} onClick={handleSubmit} type="button">
        {busy ? "Working..." : mode === "login" ? "Enter dashboard" : "Create account and continue"}
      </button>
    </section>
  );
}
