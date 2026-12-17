import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import { getErrorMessage } from "../service/api";
import { resendRegistrationOtp, verifyRegistrationOtp } from "../service/noteService";
import "./register.css";

const OTP_LENGTH = 6;
const RESEND_COOLDOWN_SECONDS = 60;

export default function RegistrationVerification() {
  const location = useLocation();
  const navigate = useNavigate();
  const email = location.state?.email || sessionStorage.getItem("registrationEmail") || "";
  const [digits, setDigits] = useState(Array(OTP_LENGTH).fill(""));
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);
  const [resendSeconds, setResendSeconds] = useState(() => {
    const availableAt = Number(sessionStorage.getItem("registrationResendAt") || 0);
    return Math.max(0, Math.ceil((availableAt - Date.now()) / 1000));
  });
  const inputRefs = useRef([]);

  useEffect(() => {
    if (!email) navigate("/register", { replace: true });
  }, [email, navigate]);

  useEffect(() => {
    if (resendSeconds <= 0) return undefined;
    const timer = window.setTimeout(() => setResendSeconds((seconds) => Math.max(0, seconds - 1)), 1000);
    return () => window.clearTimeout(timer);
  }, [resendSeconds]);

  const fillDigits = (start, value) => {
    const numbers = value.replace(/\D/g, "").slice(0, OTP_LENGTH - start);
    if (!numbers) return;
    setDigits((current) => {
      const next = [...current];
      [...numbers].forEach((digit, offset) => { next[start + offset] = digit; });
      return next;
    });
    inputRefs.current[Math.min(start + numbers.length, OTP_LENGTH - 1)]?.focus();
    setError("");
  };

  const handleChange = (index, value) => {
    const numbers = value.replace(/\D/g, "");
    if (numbers.length > 1) {
      fillDigits(index, numbers);
      return;
    }
    setDigits((current) => current.map((digit, position) => position === index ? numbers : digit));
    setError("");
    if (numbers && index < OTP_LENGTH - 1) inputRefs.current[index + 1]?.focus();
  };

  const handleKeyDown = (index, event) => {
    if (event.key === "Backspace") {
      event.preventDefault();
      if (digits[index]) {
        setDigits((current) => current.map((digit, position) => position === index ? "" : digit));
      } else if (index > 0) {
        setDigits((current) => current.map((digit, position) => position === index - 1 ? "" : digit));
        inputRefs.current[index - 1]?.focus();
      }
    } else if (event.key === "ArrowLeft" && index > 0) {
      inputRefs.current[index - 1]?.focus();
    } else if (event.key === "ArrowRight" && index < OTP_LENGTH - 1) {
      inputRefs.current[index + 1]?.focus();
    }
  };

  const handlePaste = (event, index) => {
    const pasted = event.clipboardData.getData("text").replace(/\D/g, "");
    if (!pasted) return;
    event.preventDefault();
    fillDigits(pasted.length >= OTP_LENGTH ? 0 : index, pasted);
  };

  const verify = async (event) => {
    event.preventDefault();
    setError("");
    setSuccess("");
    setLoading(true);
    try {
      await verifyRegistrationOtp({ email, otp: digits.join("") });
      setSuccess("Your email is verified and your account is ready. Redirecting to login…");
      sessionStorage.removeItem("registrationEmail");
      sessionStorage.removeItem("registrationResendAt");
      window.setTimeout(() => navigate("/login", { replace: true }), 900);
    } catch (requestError) {
      setError(getErrorMessage(requestError, "Verification failed. Please try again."));
    } finally {
      setLoading(false);
    }
  };

  const resend = async () => {
    setError("");
    setSuccess("");
    setLoading(true);
    try {
      await resendRegistrationOtp({ email });
      const availableAt = Date.now() + RESEND_COOLDOWN_SECONDS * 1000;
      sessionStorage.setItem("registrationResendAt", String(availableAt));
      setResendSeconds(RESEND_COOLDOWN_SECONDS);
      setSuccess("If a registration is pending, a new code has been sent.");
    } catch (requestError) {
      const retryAfter = requestError?.response?.data?.retry_after;
      if (retryAfter) setResendSeconds(retryAfter);
      setError(getErrorMessage(requestError, "Could not resend the code. Please try again."));
    } finally {
      setLoading(false);
    }
  };

  if (!email) return null;

  return <><Navbar /><main className="form-page"><section className="form-card register-otp-card">
    <span className="eyebrow">One last step</span>
    <h1>Verify your email</h1>
    <p>Enter the six-digit code sent to <strong>{email}</strong>. The code expires in 5 minutes.</p>
    <form className="form-fields" onSubmit={verify}>
      <fieldset className="otp-fieldset" disabled={loading}>
        <legend>6-digit verification code</legend>
        <div className="otp-inputs" dir="ltr">
          {digits.map((digit, index) => <input
            key={index}
            ref={(element) => { inputRefs.current[index] = element; }}
            className="otp-digit"
            type="text"
            inputMode="numeric"
            autoComplete={index === 0 ? "one-time-code" : "off"}
            pattern="[0-9]"
            maxLength={1}
            aria-label={`Verification code digit ${index + 1}`}
            value={digit}
            onChange={(event) => handleChange(index, event.target.value)}
            onKeyDown={(event) => handleKeyDown(index, event)}
            onPaste={(event) => handlePaste(event, index)}
          />)}
        </div>
      </fieldset>
      {error && <div className="message error" role="alert">{error}</div>}
      {success && <div className="message success" role="status">{success}</div>}
      <button className="button button-primary" disabled={loading || digits.some((digit) => !digit)}>
        {loading ? "Verifying…" : "Verify email"}
      </button>
      <button className="button button-quiet resend-button" type="button" onClick={resend} disabled={loading || resendSeconds > 0}>
        {loading ? "Please wait…" : resendSeconds > 0 ? `Resend code in ${resendSeconds}s` : "Resend verification code"}
      </button>
      <Link className="text-button" to="/register">Edit registration details</Link>
    </form>
    <p className="auth-switch">Already registered? <Link to="/login">Log in</Link></p>
  </section></main></>;
}
