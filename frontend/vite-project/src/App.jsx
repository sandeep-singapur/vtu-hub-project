import { HashRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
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

function ProtectedRoute({ children }) {
  const location = useLocation();
  return sessionStorage.getItem("access") ? children : <Navigate to="/login" replace state={{ from: `${location.pathname}${location.search}` }} />;
}

function App() {
  return (
    <HashRouter>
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
    </HashRouter>
  );
}

export default App;
