import { useEffect, useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";

export default function Navbar() {
  const [isLoggedIn, setIsLoggedIn] = useState(() => Boolean(sessionStorage.getItem("access")));
  const navigate = useNavigate();

  useEffect(() => {
    const sync = () => setIsLoggedIn(Boolean(sessionStorage.getItem("access")));
    window.addEventListener("storage", sync);
    window.addEventListener("authChange", sync);
    return () => { window.removeEventListener("storage", sync); window.removeEventListener("authChange", sync); };
  }, []);

  const logout = () => {
    sessionStorage.removeItem("access");
    sessionStorage.removeItem("refresh");
    setIsLoggedIn(false);
    window.dispatchEvent(new Event("authChange"));
    navigate("/");
  };

  return <header className="navbar">
    <Link to="/" className="brand"><span className="brand-mark">V</span><span>VTU<span>Hub</span></span></Link>
    <nav className="nav-links" aria-label="Main navigation">
      <NavLink to="/" end>Home</NavLink><NavLink to="/notes">Explore</NavLink><NavLink to="/upload">Upload</NavLink>{isLoggedIn && <NavLink to="/dashboard">My dashboard</NavLink>}
    </nav>
    <div className="nav-actions">{isLoggedIn ? <button className="button button-quiet" onClick={logout}>Log out</button> : <><Link className="button button-quiet" to="/login">Log in</Link><Link className="button button-primary" to="/register">Get started</Link></>}</div>
  </header>;
}
