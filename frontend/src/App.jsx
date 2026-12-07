import { useCallback, useState } from 'react';
import { BrowserRouter as Router, Navigate, Routes, Route } from 'react-router-dom';
import { isAuthenticated, logout } from './api';
import './App.css';
import Header from './components/header/HeaderComponent';
import HomeComponent from './components/home/HomeComponent';
import JobInfoComponent from './components/job-info/JobInfoComponent';
import InterviewComponent from './components/interview/InterviewComponent';
import SummaryComponent from './components/summary/SummaryComponent';
import SignIn from './pages/SignIn';

function App() {
  const [signedIn, setSignedIn] = useState(isAuthenticated);

  const signOut = useCallback(() => {
    logout();
    setSignedIn(false);
  }, []);

  const signIn = <SignIn onSignIn={() => setSignedIn(true)} />;

  return (
    <Router>
      <div className="app-container">
        <Header signedIn={signedIn} onSignOut={signOut} />
        <main className="main-content">
          <Routes>
            <Route path="/" element={<HomeComponent />} />
            <Route path="/job-info" element={signedIn ? <JobInfoComponent onUnauthorized={signOut} /> : signIn} />
            <Route path="/interview/:sessionId" element={signedIn ? <InterviewComponent onUnauthorized={signOut} /> : signIn} />
            <Route path="/summary/:sessionId" element={signedIn ? <SummaryComponent onUnauthorized={signOut} /> : signIn} />
            <Route path="/interview" element={<Navigate to="/job-info" replace />} />
            <Route path="/summary" element={<Navigate to="/job-info" replace />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
