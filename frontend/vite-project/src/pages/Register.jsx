import { useCallback, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import { getErrorMessage } from "../service/api";
import { loginWithGoogle, registerStudent } from "../service/noteService";
import GoogleLoginButton from "../components/GoogleLoginButton";
import "./register.css";

export default function Register() {
  const [form, setForm] = useState({ username: "", email: "", password: "", confirmPassword: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const change = (event) => setForm((current) => ({ ...current, [event.target.name]: event.target.value }));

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
    event.preventDefault(); setError("");
    if (form.password.length < 8) { setError("Use a password with at least 8 characters."); return; }
    if (form.password !== form.confirmPassword) { setError("The passwords do not match."); return; }
    setLoading(true);
    try {
      const email = form.email.trim().toLowerCase();
      await registerStudent({ username: form.username.trim(), email, password: form.password });
      sessionStorage.setItem("registrationEmail", email);
      sessionStorage.setItem("registrationResendAt", String(Date.now() + 60_000));
      navigate("/verify-registration", { state: { email } });
    } catch (requestError) { setError(getErrorMessage(requestError, "Registration could not be confirmed. Check your email for a verification code before retrying.")); }
    finally { setLoading(false); }
  };

  return <><Navbar /><main className="form-page"><section className="form-card register-otp-card">
    <span className="eyebrow">Join the study community</span>
    <h1>Create your account</h1>
    <p>Save time finding helpful notes and share what you’ve learned.</p>
    <form className="form-fields" onSubmit={submit}>
      <div className="field"><label htmlFor="username">Username</label><input id="username" name="username" autoComplete="username" value={form.username} onChange={change} required maxLength={150} /></div>
      <div className="field"><label htmlFor="email">Gmail address</label><input id="email" name="email" type="email" autoComplete="email" value={form.email} onChange={change} required maxLength={254} /></div>
      <div className="field"><label htmlFor="password">Password</label><input id="password" name="password" type="password" autoComplete="new-password" value={form.password} onChange={change} required minLength={8} /></div>
      <div className="field"><label htmlFor="confirmPassword">Confirm password</label><input id="confirmPassword" name="confirmPassword" type="password" autoComplete="new-password" value={form.confirmPassword} onChange={change} required /></div>
      {error && <div className="message error" role="alert">{error}</div>}
      <button className="button button-primary" disabled={loading}>{loading ? "Sending code…" : "Send verification code"}</button>
    </form>
    <div className="auth-divider"><span>or</span></div><GoogleLoginButton onCredential={signInWithGoogle} loading={loading} />
    <p className="auth-switch">Already registered? <Link to="/login">Log in</Link></p>
  </section></main></>;
}
