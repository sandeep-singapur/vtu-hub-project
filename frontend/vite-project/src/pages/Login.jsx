import { useCallback, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import { getErrorMessage } from "../service/api";
import { loginStudent, loginWithGoogle } from "../service/noteService";
import GoogleLoginButton from "../components/GoogleLoginButton";

export default function Login() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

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
    event.preventDefault(); setError(""); setLoading(true);
    try {
      const { data } = await loginStudent({ username: username.trim(), password });
      sessionStorage.setItem("access", data.access); sessionStorage.setItem("refresh", data.refresh);
      sessionStorage.setItem("username", username.trim()); window.dispatchEvent(new Event("authChange"));
      navigate(location.state?.from || "/dashboard", { replace: true });
    } catch (requestError) { setError(getErrorMessage(requestError, "Unable to log in. Please try again.")); }
    finally { setLoading(false); }
  };

  return <><Navbar /><main className="form-page"><section className="form-card"><span className="eyebrow">Welcome back</span><h1>Log in to VTUHub</h1><p>Your next study session is one login away.</p><form className="form-fields" onSubmit={submit}>
    <div className="field"><label htmlFor="username">Username</label><input id="username" autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} required /></div>
    <div className="field"><label htmlFor="password">Password</label><input id="password" type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required /></div>
    {error && <div className="message error" role="alert">{error}</div>}
    <button className="button button-primary" disabled={loading}>{loading ? "Logging in…" : "Log in"}</button>
  </form><div className="auth-divider"><span>or</span></div><GoogleLoginButton onCredential={signInWithGoogle} loading={loading} /><p className="auth-switch">New to VTUHub? <Link to="/register">Create an account</Link></p></section></main></>;
}
