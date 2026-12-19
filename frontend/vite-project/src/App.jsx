import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import Home from "./pages/Home";
import NotesList from "./pages/NotesList";
import NoteDetails from "./pages/NoteDetails";
import UploadNotes from "./pages/UploadNotes";
import Dashboard from "./pages/Dashboard";
import Login from "./pages/Login";
import Register from "./pages/Register";
import RegistrationVerification from "./pages/RegistrationVerification";
import Footer from "./components/Footer";
import FooterInfoPage from "./pages/FooterInfoPage";
import About from "./pages/About";
import Seo from "./components/Seo";

const routeMetadata = {
  "/": { title: "VTU Hub - VTU Notes, Study Materials and Resources", description: "Find and share VTU notes, engineering study materials, semester resources, and student-created learning guides on VTU Hub." },
  "/notes": { title: "VTU Notes and Study Materials | VTU Hub", description: "Explore approved VTU notes and study materials. Search by subject, semester, branch, or topic and find resources shared by students." },
  "/about": { title: "About VTU Hub | Student Learning Resources", description: "Learn how VTU Hub helps Visvesvaraya Technological University students find and share academic study materials." },
  "/contact": { title: "Contact VTU Hub", description: "Contact VTU Hub with questions, feedback, or ideas about the student-powered VTU study materials library." },
  "/help": { title: "VTU Hub Help and FAQs", description: "Get help finding VTU notes, sharing study materials, and using the VTU Hub learning resource library." },
  "/privacy": { title: "Privacy Policy | VTU Hub", description: "Read about privacy and personal information on VTU Hub." },
  "/terms": { title: "Terms of Service | VTU Hub", description: "Review the terms for using VTU Hub and its student-shared resources." },
};

const privatePaths = new Set(["/login", "/register", "/verify-registration", "/upload", "/dashboard"]);

function RouteSeo() {
  const { pathname: currentPath } = useLocation();
  const pathname = currentPath.replace(/\/+$/, "") || "/";
  const noteDetail = /^\/notes\/[^/]+\/?$/.test(pathname);
  const metadata = routeMetadata[pathname] || (noteDetail
    ? { title: "VTU Study Notes | VTU Hub", description: "Open approved study notes shared by VTU students." }
    : { title: "VTU Hub", description: "VTU notes and study materials." });
  const noindex = privatePaths.has(pathname) || (!routeMetadata[pathname] && !noteDetail);
  const structuredData = pathname === "/" ? {
    "@context": "https://schema.org",
    "@graph": [
      { "@type": "Organization", "@id": "https://vtuhub-project.vercel.app/#organization", name: "VTU Hub", url: "https://vtuhub-project.vercel.app/", logo: "https://vtuhub-project.vercel.app/favicon.svg", description: "A student-powered library for VTU notes and study resources." },
      { "@type": "WebSite", "@id": "https://vtuhub-project.vercel.app/#website", url: "https://vtuhub-project.vercel.app/", name: "VTU Hub", description: metadata.description, publisher: { "@id": "https://vtuhub-project.vercel.app/#organization" }, inLanguage: "en" },
    ],
  } : undefined;
  return <Seo {...metadata} path={pathname} noindex={noindex} structuredData={structuredData} />;
}

function ProtectedRoute({ children }) {
  const location = useLocation();
  return sessionStorage.getItem("access") ? children : <Navigate to="/login" replace state={{ from: `${location.pathname}${location.search}` }} />;
}

function App() {
  return (
    <BrowserRouter>
      <RouteSeo />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/notes" element={<NotesList />} />
        <Route path="/notes/:id" element={<NoteDetails />} />
        <Route path="/upload" element={<ProtectedRoute><UploadNotes /></ProtectedRoute>} />
        <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/verify-registration" element={<RegistrationVerification />} />
        <Route path="/about" element={<About />} />
        <Route path="/contact" element={<FooterInfoPage />} />
        <Route path="/help" element={<FooterInfoPage />} />
        <Route path="/privacy" element={<FooterInfoPage />} />
        <Route path="/terms" element={<FooterInfoPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      <Footer />
    </BrowserRouter>
  );
}

export default App;
