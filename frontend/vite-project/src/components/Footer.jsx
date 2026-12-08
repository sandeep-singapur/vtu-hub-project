import { Link } from "react-router-dom";
import "./Footer.css";

const linkGroups = [
  {
    title: "Quick links",
    links: [
      ["Home", "/"],
      ["Explore notes", "/notes"],
      ["Upload notes", "/upload"],
      ["Log in", "/login"],
      ["Register", "/register"],
    ],
  },
  {
    title: "Resources",
    links: [
      ["About VTUHub", "/about"],
      ["Contact", "/contact"],
      ["Help / FAQ", "/help"],
    ],
  },
];

const socialLinks = ["GitHub", "LinkedIn", "Instagram"];

export default function Footer() {
  return (
    <footer className="site-footer">
      <div className="footer-main">
        <div className="footer-brand-column">
          <Link to="/" className="brand footer-brand" aria-label="VTUHub home">
            <span className="brand-mark">V</span>
            <span>VTU<span>Hub</span></span>
          </Link>
          <p>A student-powered library for sharing notes and making every study session count.</p>
          <p className="footer-tagline">Made for VTU Students, by Students.</p>
        </div>

        {linkGroups.map(({ title, links }) => (
          <nav className="footer-column" aria-label={title} key={title}>
            <h2>{title}</h2>
            {links.map(([label, to]) => <Link key={label} to={to}>{label}</Link>)}
          </nav>
        ))}

        <div className="footer-column">
          <h2>Follow VTUHub</h2>
          {socialLinks.map((label) => (
            <span className="footer-placeholder" key={label}>{label} <em>(URL to be added)</em></span>
          ))}
        </div>
      </div>

      <div className="footer-bottom">
        <span>© {new Date().getFullYear()} VTUHub. All rights reserved.</span>
        <nav aria-label="Legal">
          <Link to="/privacy">Privacy Policy</Link>
          <Link to="/terms">Terms of Service</Link>
        </nav>
      </div>
    </footer>
  );
}
