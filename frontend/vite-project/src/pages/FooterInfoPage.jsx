import { Link, useLocation } from "react-router-dom";
import Navbar from "../components/Navbar";

const sectionTitles = {
  about: "About VTUHub",
  contact: "Contact",
  help: "Help / FAQ",
  privacy: "Privacy Policy",
  terms: "Terms of Service",
};

export default function FooterInfoPage() {
  const { pathname } = useLocation();
  const title = sectionTitles[pathname.slice(1)] || "VTUHub";

  return <>
    <Navbar />
    <main className="page-wrap footer-info-page">
      <span className="eyebrow">VTUHub information</span>
      <h1>{title}</h1>
      <p className="muted">Details for this section are being prepared. Please check back soon.</p>
      <Link className="button button-quiet" to="/">Return home</Link>
    </main>
  </>;
}
