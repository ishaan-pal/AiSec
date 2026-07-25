import { useState } from "react";
import { useAuth } from "../context/useAuth";
import { firebaseConfigured } from "../lib/firebase";
import { getAuthErrorMessage } from "../utils/authErrors";
import { LockIcon, ShieldIcon, SpinnerIcon } from "./ui/Icons";

const STEPS = [
  {
    num: "01",
    title: "Sign in",
    text: "Google or email — your workspace is tied to your account.",
    accent: "from-cyan-500/20 to-transparent",
  },
  {
    num: "02",
    title: "Upload",
    text: "Model, config, and optional dataset — validated before GPU work.",
    accent: "from-indigo-500/20 to-transparent",
  },
  {
    num: "03",
    title: "Run",
    text: "Red-team attacks, then blue-team hardening — all tracked in your history.",
    accent: "from-red-500/15 to-transparent",
  },
];

export function AuthScreen() {
  const { signInEmail, signInGoogle, health, healthError, firebaseAuthEnabled } = useAuth();

  return (
    <div className="auth-page flex flex-col">
      <AuthBackground />

      <div className="relative z-10 flex flex-1 items-center justify-center px-4 py-12 sm:py-16">
        <div className="w-full max-w-6xl grid gap-8 lg:grid-cols-[1.05fr_0.95fr] lg:gap-10">
          <section
            className="auth-card p-6 sm:p-8 lg:p-10 opacity-0 animate-auth-in-left"
            style={{ animationFillMode: "forwards" }}
          >
            <HeroHeader />
            <p className="mt-5 max-w-xl text-sm sm:text-base text-slate-400 leading-relaxed">
              Secure access to adversarial ML evaluation. Sign in once to upload models, queue GPU
              jobs, and keep your reports private to your account.
            </p>

            <div className="mt-8 grid gap-3 sm:grid-cols-3">
              {STEPS.map((step, i) => (
                <StepCard key={step.num} step={step} delay={i} />
              ))}
            </div>

            <AuthStatusPanel
              health={health}
              healthError={healthError}
              firebaseAuthEnabled={firebaseAuthEnabled}
            />
          </section>

          <section
            className="auth-card auth-card--glow p-6 sm:p-8 opacity-0 animate-auth-in-right"
            style={{ animationFillMode: "forwards" }}
          >
            <AuthForm onEmailSignIn={signInEmail} onGoogleSignIn={signInGoogle} enabled={firebaseConfigured} />
          </section>
        </div>
      </div>

      <footer className="relative z-10 pb-6 text-center text-[11px] text-slate-600 tracking-wide">
        AI Security Platform · adversarial robustness pipeline
      </footer>
    </div>
  );
}

function AuthBackground() {
  return (
    <>
      <div className="auth-page__grid" aria-hidden />
      <div
        className="auth-orb w-[420px] h-[420px] -top-32 -left-24 bg-cyan-500/25 animate-float"
        aria-hidden
      />
      <div
        className="auth-orb w-[360px] h-[360px] top-1/3 -right-20 bg-indigo-600/20 animate-float-delayed"
        aria-hidden
      />
      <div
        className="auth-orb w-[280px] h-[280px] bottom-0 left-1/3 bg-red-500/10 animate-float"
        style={{ animationDelay: "1.5s" }}
        aria-hidden
      />
      <div
        className="pointer-events-none absolute inset-0 bg-gradient-to-b from-transparent via-transparent to-[#06080d]/80"
        aria-hidden
      />
    </>
  );
}

function HeroHeader() {
  return (
    <div className="flex items-start gap-4">
      <div className="relative flex-shrink-0">
        <div
          className="absolute inset-0 rounded-2xl bg-cyan-400/30 blur-xl animate-glow-pulse"
          aria-hidden
        />
        <div className="relative flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-cyan-400 to-blue-600 text-slate-950 shadow-lg shadow-cyan-500/30">
          <ShieldIcon className="h-7 w-7" />
        </div>
      </div>
      <div>
        <p className="text-[10px] uppercase tracking-[0.4em] text-cyan-400/90 font-semibold">
          AISEC access
        </p>
        <h1 className="mt-1 font-display text-3xl sm:text-4xl font-bold text-white tracking-tight">
          <span className="bg-gradient-to-r from-white via-cyan-100 to-slate-400 bg-clip-text text-transparent">
            Sign in to continue
          </span>
        </h1>
      </div>
    </div>
  );
}

function StepCard({ step, delay }) {
  return (
    <div
      className="auth-step-card opacity-0 animate-auth-in-up"
      style={{ animationDelay: `${0.35 + delay * 0.1}s`, animationFillMode: "forwards" }}
    >
      <div
        className={`absolute inset-0 bg-gradient-to-b ${step.accent} pointer-events-none`}
        aria-hidden
      />
      <p className="relative text-[10px] font-mono text-cyan-400/80">{step.num}</p>
      <p className="relative mt-1 text-sm font-semibold text-white">{step.title}</p>
      <p className="relative mt-1.5 text-xs text-slate-500 leading-relaxed">{step.text}</p>
    </div>
  );
}

function AuthStatusPanel({ health, healthError, firebaseAuthEnabled }) {
  const ok = !healthError && health;
  const statusLabel = healthError
    ? "API offline"
    : firebaseAuthEnabled
      ? "Secured · Firebase"
      : health
        ? "Dev mode · open API"
        : "Connecting…";

  return (
    <div
      className="mt-8 rounded-2xl border border-white/[0.06] bg-slate-950/40 p-4 backdrop-blur-sm opacity-0 animate-auth-in-up"
      style={{ animationDelay: "0.65s", animationFillMode: "forwards" }}
    >
      <div className="flex items-start gap-3">
        <div className="relative mt-0.5">
          <span
            className={`block h-2.5 w-2.5 rounded-full ${
              healthError ? "bg-amber-400" : ok ? "bg-emerald-400" : "bg-slate-500"
            }`}
          />
          {ok && !healthError && (
            <span className="absolute inset-0 rounded-full bg-emerald-400 animate-ping opacity-40" />
          )}
        </div>
        <div className="min-w-0 flex-1">
          <p className="text-sm font-medium text-white flex items-center gap-2">
            <LockIcon className="h-4 w-4 text-cyan-400/80" />
            {statusLabel}
          </p>
          <p className="mt-1 text-xs text-slate-500 leading-relaxed">
            {healthError
              ? healthError
              : firebaseAuthEnabled
                ? "Your uploads and jobs are stored per account."
                : health
                  ? "Auth disabled locally — enable Firebase for production."
                  : "Checking backend…"}
          </p>
        </div>
      </div>
      {healthError && (
        <p className="mt-3 text-xs text-amber-300/90 border-t border-white/5 pt-3">
          Run <code className="text-cyan-200/90">make dev</code> then refresh.
        </p>
      )}
    </div>
  );
}

function AuthForm({ onEmailSignIn, onGoogleSignIn, enabled }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSignUp, setIsSignUp] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [focusedField, setFocusedField] = useState(null);

  async function handleEmailSubmit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await onEmailSignIn(email.trim(), password, isSignUp);
    } catch (err) {
      setError(getAuthErrorMessage(err, isSignUp ? "Sign-up" : "Sign-in"));
    } finally {
      setBusy(false);
    }
  }

  async function handleGoogleSubmit() {
    setBusy(true);
    setError(null);
    try {
      await onGoogleSignIn();
    } catch (err) {
      setError(getAuthErrorMessage(err, "Google sign-in"));
    } finally {
      setBusy(false);
    }
  }

  if (!enabled) {
    return (
      <div className="space-y-4 py-4">
        <LockIcon className="h-12 w-12 text-amber-400/90" />
        <h2 className="font-display text-xl font-bold text-white">Firebase not configured</h2>
        <p className="text-sm text-slate-400 leading-relaxed">
          Add <code className="text-cyan-300/90">VITE_FIREBASE_*</code> to{" "}
          <code className="text-slate-300">frontend/.env.local</code>.
        </p>
        <div className="alert-warning text-sm">Restart the dev server after updating env.</div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-display text-2xl font-bold text-white">
          {isSignUp ? "Create account" : "Welcome back"}
        </h2>
        <p className="mt-1.5 text-sm text-slate-400">
          {isSignUp
            ? "Start securing your models in minutes."
            : "Pick up where you left off."}
        </p>
      </div>

      <div className="auth-mode-pill">
        <div
          className="auth-mode-pill__indicator"
          style={{
            left: isSignUp ? "calc(50% - 2px)" : "4px",
            width: "calc(50% - 4px)",
            marginLeft: isSignUp ? "4px" : "0",
          }}
        />
        <button
          type="button"
          onClick={() => {
            setIsSignUp(false);
            setError(null);
          }}
          className={`relative z-10 flex-1 py-2.5 text-xs font-semibold uppercase tracking-wider transition-colors ${
            !isSignUp ? "text-white" : "text-slate-500 hover:text-slate-300"
          }`}
        >
          Sign in
        </button>
        <button
          type="button"
          onClick={() => {
            setIsSignUp(true);
            setError(null);
          }}
          className={`relative z-10 flex-1 py-2.5 text-xs font-semibold uppercase tracking-wider transition-colors ${
            isSignUp ? "text-white" : "text-slate-500 hover:text-slate-300"
          }`}
        >
          Sign up
        </button>
      </div>

      <button type="button" onClick={handleGoogleSubmit} disabled={busy} className="auth-btn-google">
        <GoogleIcon />
        {busy ? <SpinnerIcon /> : "Continue with Google"}
      </button>

      <div className="flex items-center gap-3 text-[10px] uppercase tracking-[0.3em] text-slate-600">
        <span className="h-px flex-1 bg-gradient-to-r from-transparent to-white/15" />
        email
        <span className="h-px flex-1 bg-gradient-to-l from-transparent to-white/15" />
      </div>

      <form onSubmit={handleEmailSubmit} className="space-y-4">
        <label className="block">
          <span className="sr-only">Email</span>
          <input
            type="email"
            required
            placeholder="you@company.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            onFocus={() => setFocusedField("email")}
            onBlur={() => setFocusedField(null)}
            className={`auth-input ${focusedField === "email" ? "scale-[1.01]" : ""}`}
          />
        </label>
        <label className="block">
          <span className="sr-only">Password</span>
          <input
            type="password"
            required
            minLength={6}
            placeholder="••••••••"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            onFocus={() => setFocusedField("password")}
            onBlur={() => setFocusedField(null)}
            className={`auth-input ${focusedField === "password" ? "scale-[1.01]" : ""}`}
          />
        </label>

        {error && (
          <p className="alert-error text-sm animate-auth-in-up" style={{ animationDuration: "0.3s" }}>
            {error}
          </p>
        )}

        <button type="submit" disabled={busy} className="auth-btn-submit">
          {busy ? (
            <span className="inline-flex items-center justify-center gap-2 text-white">
              <SpinnerIcon />
              {isSignUp ? "Creating account…" : "Signing in…"}
            </span>
          ) : (
            <span>{isSignUp ? "Create account" : "Sign in"}</span>
          )}
        </button>
      </form>
    </div>
  );
}

function GoogleIcon() {
  return (
    <svg className="h-5 w-5 flex-shrink-0" viewBox="0 0 24 24" aria-hidden>
      <path
        fill="#4285F4"
        d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
      />
      <path
        fill="#34A853"
        d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
      />
      <path
        fill="#FBBC05"
        d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
      />
      <path
        fill="#EA4335"
        d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
      />
    </svg>
  );
}
