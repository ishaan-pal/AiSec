import { useState } from "react";
import { useAuth } from "../context/useAuth";
import { firebaseConfigured } from "../lib/firebase";
import { getAuthErrorMessage } from "../utils/authErrors";
import { SpinnerIcon, LockIcon } from "./ui/Icons";

export function LoginModal() {
  const { loginOpen, setLoginOpen, signInEmail, signInGoogle, firebaseAuthEnabled } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSignUp, setIsSignUp] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  if (!loginOpen) return null;

  if (!firebaseConfigured) {
    return (
      <AuthOverlay onClose={() => setLoginOpen(false)} closable>
        <div className="text-center space-y-3">
          <LockIcon className="w-10 h-10 text-amber-400 mx-auto" />
          <h2 className="text-lg font-bold text-white">Dev mode — no Firebase</h2>
          <p className="text-sm text-gray-400">
            Add Firebase env vars to <code className="text-gray-500">frontend/.env.local</code> for
            real sign-in. API is open until then.
          </p>
          <button type="button" onClick={() => setLoginOpen(false)} className="btn-primary w-full">
            Continue without sign-in
          </button>
        </div>
      </AuthOverlay>
    );
  }

  async function handleEmail(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await signInEmail(email.trim(), password, isSignUp);
    } catch (err) {
      setError(getAuthErrorMessage(err, isSignUp ? "Sign-up" : "Sign-in"));
    } finally {
      setBusy(false);
    }
  }

  async function handleGoogle() {
    setBusy(true);
    setError(null);
    try {
      await signInGoogle();
    } catch (err) {
      setError(getAuthErrorMessage(err, "Google sign-in"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthOverlay onClose={firebaseAuthEnabled ? undefined : () => setLoginOpen(false)} closable={!firebaseAuthEnabled}>
      <div className="space-y-6">
        <div className="text-center">
          <LockIcon className="w-10 h-10 text-brand mx-auto mb-3" />
          <h2 className="text-xl font-bold text-white">
            {isSignUp ? "Create account" : "Sign in"}
          </h2>
          <p className="text-sm text-gray-500 mt-1">
            Firebase Authentication · your uploads &amp; jobs are stored per account
          </p>
        </div>

        <button
          type="button"
          onClick={handleGoogle}
          disabled={busy}
          className="w-full py-3 rounded-xl border border-surface-border bg-white text-gray-900
                     font-medium text-sm hover:bg-gray-100 transition-colors flex items-center justify-center gap-2"
        >
          Continue with Google
        </button>

        <div className="flex items-center gap-3 text-xs text-gray-600">
          <span className="flex-1 h-px bg-surface-border" />
          or email
          <span className="flex-1 h-px bg-surface-border" />
        </div>

        <form onSubmit={handleEmail} className="space-y-3">
          <input
            type="email"
            required
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full px-4 py-3 rounded-xl bg-surface-overlay border border-surface-border text-white text-sm"
          />
          <input
            type="password"
            required
            minLength={6}
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full px-4 py-3 rounded-xl bg-surface-overlay border border-surface-border text-white text-sm"
          />
          {error && <p className="alert-error text-sm">{error}</p>}
          <button type="submit" disabled={busy} className="btn-primary w-full py-3">
            {busy ? <SpinnerIcon /> : isSignUp ? "Sign up" : "Sign in"}
          </button>
        </form>

        <button
          type="button"
          onClick={() => setIsSignUp((v) => !v)}
          className="btn-ghost w-full justify-center text-sm"
        >
          {isSignUp ? "Already have an account? Sign in" : "Need an account? Sign up"}
        </button>
      </div>
    </AuthOverlay>
  );
}

function AuthOverlay({ children, onClose, closable = true }) {
  return (
    <>
      <div
        className="fixed inset-0 z-[60] bg-black/70 backdrop-blur-sm"
        onClick={closable ? onClose : undefined}
        aria-hidden
      />
      <div
        className="fixed inset-x-4 top-[12%] sm:inset-x-auto sm:left-1/2 sm:-translate-x-1/2 z-[70]
                   w-full sm:max-w-md glass-panel rounded-2xl p-6 sm:p-8 shadow-2xl animate-slide-up"
        role="dialog"
      >
        {children}
      </div>
    </>
  );
}
