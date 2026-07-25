import { useState, useEffect, useCallback, useRef } from "react";
import {
  onAuthStateChanged,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  getRedirectResult,
  signInWithRedirect,
  signInWithPopup,
  signOut,
} from "firebase/auth";
import { firebaseAuth, firebaseConfigured, googleProvider } from "../lib/firebase";
import { getHealth, getPlatformStats } from "../api";
import { setTokenProvider, setUnauthorizedHandler } from "../utils/apiClient";
import { AuthContext } from "./authContext";

const AUTH_LOADING_TIMEOUT_MS = 10_000;

export function AuthProvider({ children }) {
  const [user, setUser] = useState(firebaseAuth?.currentUser ?? null);
  const [loading, setLoading] = useState(true);
  const [authReady, setAuthReady] = useState(false);
  const [loginOpen, setLoginOpen] = useState(false);
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState(null);
  const [stats, setStats] = useState(null);
  const authStateRef = useRef({
    authReady: false,
    user: firebaseAuth?.currentUser ?? null,
    firebaseAuthEnabled: false,
  });

  const firebaseAuthEnabled = health?.firebase_auth === true;
  const mustSignIn = firebaseAuthEnabled && authReady && !user;

  useEffect(() => {
    authStateRef.current = {
      authReady,
      user,
      firebaseAuthEnabled,
    };
  }, [authReady, user, firebaseAuthEnabled]);

  const refreshStats = useCallback(async () => {
    let h = null;
    try {
      h = await getHealth(3);
      setHealth(h);
      setHealthError(null);
    } catch (err) {
      setHealth(null);
      setHealthError(err?.message || "Could not reach the API");
    }

    const needsAuth = h?.firebase_auth === true;
    const currentUser = firebaseAuth?.currentUser ?? null;

    if (!needsAuth || currentUser) {
      try {
        const s = await getPlatformStats();
        setStats(s);
      } catch {
        setStats(null);
      }
    } else {
      setStats(null);
    }
  }, []);

  const finishAuthInit = useCallback(() => {
    setAuthReady(true);
    setLoading(false);
    refreshStats();
  }, [refreshStats]);

  useEffect(() => {
    if (!firebaseConfigured || !firebaseAuth) {
      const id = setTimeout(finishAuthInit, 0);
      return () => clearTimeout(id);
    }

    let active = true;
    let finished = false;

    const finishOnce = () => {
      if (!active || finished) return;
      finished = true;
      finishAuthInit();
    };

    const timeoutId = setTimeout(finishOnce, AUTH_LOADING_TIMEOUT_MS);

    getRedirectResult(firebaseAuth)
      .then((result) => {
        if (!active) return;
        if (result?.user) setUser(result.user);
        finishOnce();
      })
      .catch(() => {
        if (active) finishOnce();
      });

    const unsub = onAuthStateChanged(firebaseAuth, (u) => {
      if (!active) return;
      setUser(u);
      finishOnce();
    });

    return () => {
      active = false;
      clearTimeout(timeoutId);
      unsub();
    };
  }, [finishAuthInit]);

  useEffect(() => {
    setTokenProvider(async () => {
      if (!user) return null;
      return user.getIdToken(true);
    });
    return () => setTokenProvider(null);
  }, [user]);

  useEffect(() => {
    if (mustSignIn) {
      const id = setTimeout(() => setLoginOpen(true), 0);
      return () => clearTimeout(id);
    }
    return undefined;
  }, [mustSignIn]);

  useEffect(() => {
    if (user) {
      const id = setTimeout(() => setLoginOpen(false), 0);
      return () => clearTimeout(id);
    }
    return undefined;
  }, [user]);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      const current = authStateRef.current;
      if (!current.firebaseAuthEnabled) return;
      if (!current.authReady) return;
      if (!current.user) {
        setLoginOpen(true);
      }
    });
    return () => setUnauthorizedHandler(null);
  }, []);

  async function signInEmail(email, password, isSignUp) {
    if (!firebaseAuth) throw new Error("Firebase is not configured");
    if (isSignUp) {
      const credential = await createUserWithEmailAndPassword(firebaseAuth, email, password);
      setUser(credential.user);
    } else {
      const credential = await signInWithEmailAndPassword(firebaseAuth, email, password);
      setUser(credential.user);
    }
    setAuthReady(true);
    setLoading(false);
    setLoginOpen(false);
    await refreshStats();
  }

  async function signInGoogle() {
    if (!firebaseAuth || !googleProvider) throw new Error("Firebase is not configured");
    try {
      const result = await signInWithPopup(firebaseAuth, googleProvider);
      setUser(result.user);
      setAuthReady(true);
      setLoading(false);
      setLoginOpen(false);
      await refreshStats();
    } catch (err) {
      const code = err?.code || "";
      if (code === "auth/popup-blocked" || code === "auth/cancelled-popup-request") {
        await signInWithRedirect(firebaseAuth, googleProvider);
        return;
      }
      throw err;
    }
  }

  async function signOutUser() {
    if (firebaseAuth) await signOut(firebaseAuth);
    setUser(null);
    setLoginOpen(firebaseAuthEnabled);
    await refreshStats();
  }

  const value = {
    user,
    loading,
    mustSignIn,
    firebaseConfigured,
    firebaseAuthEnabled,
    loginOpen,
    setLoginOpen,
    signInEmail,
    signInGoogle,
    signOut: signOutUser,
    refreshStats,
    health,
    healthError,
    stats,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
