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
  const isContact = pathname === "/contact";
  const isHelp = pathname === "/help";

  return <>
    <Navbar />
    <main className="page-wrap footer-info-page">
      <span className="eyebrow">VTUHub information</span>
      <h1>{title}</h1>
      {isContact ? <>
        <p className="muted">Have a question, an idea, or feedback about VTUHub? Get in touch by email or connect on GitHub, Instagram, and LinkedIn.</p>
        <div className="info-contact-card">
          <span className="info-card-icon" aria-hidden="true">↗</span>
          <div><h2>Get in touch</h2><p>Email <a href="mailto:ssandeepsingapur@gmail.com">ssandeepsingapur@gmail.com</a>, or connect through either profile.</p>
            <div className="info-contact-links"><a className="button button-primary" href="mailto:ssandeepsingapur@gmail.com">Send an email <span aria-hidden="true">↗</span></a>
              <a className="button button-quiet" href="https://github.com/sandeep-singapur" target="_blank" rel="noreferrer">GitHub <span aria-hidden="true">↗</span></a>
              <a className="button button-quiet" href="https://www.instagram.com/im.sandeep___33?lqvp=emt4Y2czMDJleHAx" target="_blank" rel="noreferrer">Instagram <span aria-hidden="true">↗</span></a>
              <a className="button button-quiet" href="https://www.linkedin.com/in/sandeep-singapur-43baa9388?utm_source=share_via&utm_content=profile&utm_medium=member_android" target="_blank" rel="noreferrer">LinkedIn <span aria-hidden="true">↗</span></a>
            </div>
          </div>
        </div>
      </> : isHelp ? <>
        <p className="muted">Quick answers to help you find, share, and manage study materials on VTUHub.</p>
        <div className="info-faq-list">
          <details><summary>How do I find notes for my subject?</summary><p>Open Explore from the main navigation. Browse the available notes or use search and filters to narrow results by subject, semester, or keyword.</p></details>
          <details><summary>How can I share my notes?</summary><p>Choose Upload in the main navigation and sign in when prompted. Add the resource details and select your notes file to submit it for review.</p></details>
          <details><summary>Do I need an account to upload notes?</summary><p>Yes. Sign in or create a VTUHub account to upload materials and access your student dashboard.</p></details>
          <details><summary>How do I download a resource?</summary><p>Open a note from Explore to view its details. Use the download option on the note page when it is available.</p></details>
          <details><summary>Where can I get more help?</summary><p>Contact us through the <Link to="/contact">Contact page</Link> and share your question or feedback on GitHub.</p></details>
        </div>
      </> : <p className="muted">Details for this section are being prepared. Please check back soon.</p>}
      <Link className="button button-quiet" to="/">Return home</Link>
    </main>
  </>;
}
