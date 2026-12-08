import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import { getErrorMessage } from "../service/api";
import { loginWithGoogle, registerStudent, resendRegistrationOtp, verifyRegistrationOtp } from "../service/noteService";
import GoogleLoginButton from "../components/GoogleLoginButton";
import "./register.css";

export default function Register() {
  const [form, setForm] = useState({ username: "", email: "", password: "", confirmPassword: "" });
  const [otp, setOtp] = useState("");
  const [stage, setStage] = useState("registration");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);
  const [resendSeconds, setResendSeconds] = useState(0);
  const navigate = useNavigate();
  const change = (event) => setForm((current) => ({ ...current, [event.target.name]: event.target.value }));

  useEffect(() => {
    if (resendSeconds <= 0) return undefined;
    const timer = window.setTimeout(() => setResendSeconds((seconds) => Math.max(0, seconds - 1)), 1000);
    return () => window.clearTimeout(timer);
  }, [resendSeconds]);

  const signInWithGoogle = useCallback(async (credential) => {
    setError(""); setLoading(true);
    try {
      const { data } = await loginWithGoogle(credential);
      sessionStorage.setItem("access", data.access); sessionStorage.setItem("refresh", data.refresh);
      sessionStorage.setItem("username", data.username); window.dispatchEvent(new Event("authChange"));
      navigate("/", { replace: true });
    } catch (requestError) { setError(getErrorMessage(requestError, "Google sign-in failed. Please try again.")); }
    finally { setLoading(false); }
  }, [navigate]);

  const submit = async (event) => {
    event.preventDefault(); setError(""); setSuccess("");
    if (form.password.length < 8) { setError("Use a password with at least 8 characters."); return; }
    if (form.password !== form.confirmPassword) { setError("The passwords do not match."); return; }
    setLoading(true);
    try {
      await registerStudent({ username: form.username.trim(), email: form.email.trim(), password: form.password });
      setStage("verification"); setResendSeconds(60);
      setSuccess(`A 6-digit verification code was sent to ${form.email.trim()}.`);
    } catch (requestError) { setError(getErrorMessage(requestError, "Could not send a verification code. Please try again.")); }
    finally { setLoading(false); }
  };

  const verify = async (event) => {
    event.preventDefault(); setError(""); setSuccess(""); setLoading(true);
    try {
      await verifyRegistrationOtp({ email: form.email.trim(), otp });
      setSuccess("Your email is verified and your account is ready. Redirecting to login…");
      window.setTimeout(() => navigate("/login", { replace: true }), 900);
    } catch (requestError) { setError(getErrorMessage(requestError, "Verification failed. Please try again.")); }
    finally { setLoading(false); }
  };

  const resend = async () => {
    setError(""); setSuccess(""); setLoading(true);
    try {
      await resendRegistrationOtp({ email: form.email.trim() });
      setResendSeconds(60); setSuccess("If a registration is pending, a new code has been sent.");
    } catch (requestError) {
      const retry = requestError?.response?.data?.retry_after;
      if (retry) setResendSeconds(retry);
      setError(getErrorMessage(requestError, "Could not resend the code. Please try again."));
    } finally { setLoading(false); }
  };

  return <><Navbar /><main className="form-page"><section className="form-card register-otp-card">
    <span className="eyebrow">Join the study community</span>
    <h1>{stage === "registration" ? "Create your account" : "Verify your email"}</h1>
    <p>{stage === "registration" ? "Save time finding helpful notes and share what you’ve learned." : `Enter the 6-digit code sent to ${form.email}. The code expires in 5 minutes.`}</p>
    {stage === "registration" ? <form className="form-fields" onSubmit={submit}>
      <div className="field"><label htmlFor="username">Username</label><input id="username" name="username" autoComplete="username" value={form.username} onChange={change} required maxLength={150} /></div>
      <div className="field"><label htmlFor="email">Gmail address</label><input id="email" name="email" type="email" autoComplete="email" value={form.email} onChange={change} required /></div>
      <div className="field"><label htmlFor="password">Password</label><input id="password" name="password" type="password" autoComplete="new-password" value={form.password} onChange={change} required minLength={8} /></div>
      <div className="field"><label htmlFor="confirmPassword">Confirm password</label><input id="confirmPassword" name="confirmPassword" type="password" autoComplete="new-password" value={form.confirmPassword} onChange={change} required /></div>
      {error && <div className="message error" role="alert">{error}</div>}{success && <div className="message success" role="status">{success}</div>}
      <button className="button button-primary" disabled={loading}>{loading ? "Sending code…" : "Send verification code"}</button>
    </form> : <form className="form-fields" onSubmit={verify}>
      <div className="field"><label htmlFor="otp">6-digit verification code</label><input id="otp" name="otp" className="otp-input" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} value={otp} onChange={(event) => setOtp(event.target.value.replace(/\D/g, "").slice(0, 6))} required /></div>
      {error && <div className="message error" role="alert">{error}</div>}{success && <div className="message success" role="status">{success}</div>}
      <button className="button button-primary" disabled={loading || otp.length !== 6}>{loading ? "Verifying…" : "Verify and create account"}</button>
      <button className="button button-quiet resend-button" type="button" onClick={resend} disabled={loading || resendSeconds > 0}>{resendSeconds > 0 ? `Resend code in ${resendSeconds}s` : "Resend verification code"}</button>
      <button className="text-button" type="button" disabled={loading} onClick={() => { setStage("registration"); setError(""); setSuccess(""); setOtp(""); }}>Edit registration details</button>
    </form>}
    {stage === "registration" && <><div className="auth-divider"><span>or</span></div><GoogleLoginButton onCredential={signInWithGoogle} loading={loading} /></>}
    <p className="auth-switch">Already registered? <Link to="/login">Log in</Link></p>
  </section></main></>;
}
