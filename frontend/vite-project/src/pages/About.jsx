import { Link } from "react-router-dom";
import Navbar from "../components/Navbar";
import "./About.css";

const offers = [
  { icon: "↗", title: "Notes sharing", text: "Share the notes, summaries, and resources that helped you learn." },
  { icon: "↓", title: "Easy downloads", text: "Get useful study materials and keep them close for your next study session." },
  { icon: "◫", title: "Subject-wise materials", text: "Find resources grouped around the subjects you are studying." },
  { icon: "▤", title: "Semester-wise resources", text: "Explore materials that are easier to navigate by semester." },
  { icon: "⌕", title: "Smart search", text: "Search the library to quickly find notes relevant to your coursework." },
  { icon: "◎", title: "Student community", text: "Learn alongside VTU students who believe in helping one another." },
];

const benefits = ["Easy-to-use platform", "Student-focused resources", "Organized study materials", "Knowledge-sharing community", "Convenient access to notes"];

function LearningIllustration() {
  return <div className="about-art" aria-label="Illustration of students sharing study materials" role="img">
    <div className="art-orbit orbit-one" /><div className="art-orbit orbit-two" />
    <div className="art-spark spark-one">✦</div><div className="art-spark spark-two">✧</div>
    <div className="art-note note-back"><span /><span /><span /></div>
    <div className="art-note note-front"><div className="art-note-icon">✎</div><strong>Study together</strong><span /><span /><span /></div>
    <div className="art-bubble bubble-left">A+</div><div className="art-bubble bubble-right">↗</div>
    <div className="art-base" /><div className="art-person person-left"><i /><b /><em /></div><div className="art-person person-right"><i /><b /><em /></div>
  </div>;
}

export default function About() {
  return <>
    <Navbar />
    <main className="about-page">
      <section className="about-hero">
        <div className="about-hero-inner page-wrap">
          <div className="about-hero-copy">
            <span className="eyebrow">A student-powered learning community</span>
            <h1>About <span>VTUHub</span></h1>
            <h2>Empowering Students Through Knowledge Sharing.</h2>
            <p>VTUHub is a student-focused educational platform where Visvesvaraya Technological University students can access, share, and explore academic study materials.</p>
            <div className="about-hero-actions"><Link className="button button-primary" to="/notes">Explore notes <span aria-hidden="true">→</span></Link><Link className="about-text-link" to="/upload">Share your notes <span aria-hidden="true">↗</span></Link></div>
          </div>
          <LearningIllustration />
        </div>
      </section>

      <section className="about-intro page-wrap">
        <div className="about-intro-mark" aria-hidden="true">V</div>
        <p>Our mission is to make learning easier with one welcoming place to find academic resources, share what you know, and help each other succeed.</p>
      </section>

      <section className="about-values page-wrap" aria-label="Our mission and vision">
        <article className="about-value-card mission-card"><span className="about-card-icon" aria-hidden="true">✦</span><span className="eyebrow">Why we are here</span><h2>Our Mission</h2><p>We make academic resources more accessible and encourage students to learn together. By bringing useful materials into one place, VTUHub helps make every study session count.</p><div className="value-decoration" aria-hidden="true">01</div></article>
        <article className="about-value-card vision-card"><span className="about-card-icon" aria-hidden="true">◎</span><span className="eyebrow">Where we are going</span><h2>Our Vision</h2><p>We envision a strong student community where knowledge is freely shared and every student can access useful study materials to reach their full potential.</p><div className="value-decoration" aria-hidden="true">02</div></article>
      </section>

      <section className="about-offers-section">
        <div className="page-wrap about-offers">
          <div className="about-section-heading"><span className="eyebrow">Made for your learning journey</span><h2>What We Offer</h2><p>Everything you need to find the right material and keep moving forward.</p></div>
          <div className="about-offer-grid">{offers.map((offer, index) => <article className="about-offer-card" key={offer.title}><span className="offer-icon" aria-hidden="true">{offer.icon}</span><span className="offer-index">0{index + 1}</span><h3>{offer.title}</h3><p>{offer.text}</p></article>)}</div>
        </div>
      </section>

      <section className="about-why page-wrap">
        <div className="why-copy"><span className="eyebrow">Built around students</span><h2>Why Choose VTUHub?</h2><p>A focused, friendly place to find and share resources with your fellow VTU students.</p></div>
        <ul className="why-list">{benefits.map((benefit) => <li key={benefit}><span aria-hidden="true">✓</span>{benefit}</li>)}</ul>
      </section>

      <section className="about-goal page-wrap"><span className="goal-icon" aria-hidden="true">↗</span><div><span className="eyebrow">Our goal</span><h2>More time learning. More confidence moving forward.</h2><p>Help VTU students save time, improve their learning experience, and succeed academically.</p></div></section>

      <section className="about-cta page-wrap"><div className="cta-glow" aria-hidden="true"/><span className="eyebrow">Your next study session starts here</span><h2>Start Learning Together!</h2><p>Explore study materials, share your knowledge, and become part of the VTUHub community.</p><div className="about-cta-actions"><Link className="button button-primary" to="/notes">Explore Notes <span aria-hidden="true">→</span></Link><Link className="button button-quiet" to="/register">Join VTUHub</Link></div></section>
    </main>
  </>;
}
