/** Map Firebase auth error codes to user-facing messages. */
export function getAuthErrorMessage(err, actionLabel) {
  const code = err?.code || "";
  if (code === "auth/unauthorized-domain") {
    return "This site is not authorized for Firebase sign-in. Add this origin under Firebase Auth → Authorized domains (include localhost and 127.0.0.1).";
  }
  if (code === "auth/popup-blocked") {
    return "The sign-in popup was blocked by your browser. Allow popups for this site or use email sign-in.";
  }
  if (code === "auth/cancelled-popup-request") {
    return `${actionLabel} was cancelled before it completed.`;
  }
  if (code === "auth/network-request-failed") {
    return "Network error while contacting Firebase. Check your connection.";
  }
  if (code === "auth/invalid-credential" || code === "auth/wrong-password") {
    return "Invalid email or password.";
  }
  if (code === "auth/email-already-in-use") {
    return "An account with this email already exists. Try signing in instead.";
  }
  if (code === "auth/too-many-requests") {
    return "Too many attempts. Wait a moment and try again.";
  }
  return err?.message || `${actionLabel} failed`;
}
