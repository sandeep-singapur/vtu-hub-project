import { useEffect, useRef, useState } from "react";
import "./GoogleLoginButton.css";

const GOOGLE_SCRIPT_URL = "https://accounts.google.com/gsi/client";
let scriptPromise;
let initialized = false;
let activeCredentialHandler;

function loadGoogleScript() {
  if (window.google?.accounts?.id) return Promise.resolve();
  if (scriptPromise) return scriptPromise;

  scriptPromise = new Promise((resolve, reject) => {
    let script = document.querySelector(`script[src="${GOOGLE_SCRIPT_URL}"]`);
    if (!script) {
      script = document.createElement("script");
      script.src = GOOGLE_SCRIPT_URL;
      script.async = true;
      script.defer = true;
      document.head.appendChild(script);
    }
    script.addEventListener("load", resolve, { once: true });
    script.addEventListener("error", () => reject(new Error("Google sign-in could not be loaded.")), { once: true });
    if (window.google?.accounts?.id) resolve();
  }).catch((error) => {
    scriptPromise = undefined;
    throw error;
  });

  return scriptPromise;
}

export default function GoogleLoginButton({ onCredential, loading = false }) {
  const buttonRef = useRef(null);
  const [error, setError] = useState("");
  const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID?.trim();
  const hasPlaceholderClientId = /^your-(?:actual-)?google-client-id\.apps\.googleusercontent\.com$/i.test(clientId || "");

  useEffect(() => {
    let mounted = true;
    activeCredentialHandler = onCredential;

    if (!clientId || hasPlaceholderClientId) {
      setError("Set a real Google Web Client ID in VITE_GOOGLE_CLIENT_ID to enable Google sign-in.");
      return () => { if (activeCredentialHandler === onCredential) activeCredentialHandler = undefined; };
    }

    loadGoogleScript().then(() => {
      if (!mounted || !buttonRef.current) return;
      if (!initialized) {
        window.google.accounts.id.initialize({
          client_id: clientId,
          callback: (response) => activeCredentialHandler?.(response.credential),
        });
        initialized = true;
      }
      window.google.accounts.id.renderButton(buttonRef.current, {
        type: "standard",
        theme: "outline",
        size: "large",
        text: "continue_with",
        shape: "rectangular",
        logo_alignment: "left",
        width: Math.min(buttonRef.current.clientWidth || 360, 360),
      });
      setError("");
    }).catch((loadError) => {
      if (mounted) setError(loadError.message || "Google sign-in is temporarily unavailable.");
    });

    return () => {
      mounted = false;
      if (activeCredentialHandler === onCredential) activeCredentialHandler = undefined;
    };
  }, [clientId, hasPlaceholderClientId, onCredential]);

  return <div className="google-login-wrap" aria-busy={loading}>
    <div className={`google-login-button${loading ? " is-loading" : ""}`} ref={buttonRef} />
    {loading && <span className="google-login-loading" role="status">Signing in with Google…</span>}
    {error && <span className="google-login-note" role="status">{error}</span>}
  </div>;
}
