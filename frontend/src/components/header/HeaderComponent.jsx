import './header.css';
import { Link } from 'react-router-dom';

export default function HeaderComponent({ signedIn, onSignOut }) {
  return (
    <header className="site-header">
      <div className="header-container">
        <h1 className="logo">AI Interview Coach</h1>
        <nav className="nav-menu" aria-label="Main navigation">
          <Link to="/">Home</Link>
          <Link to="/job-info">Practice</Link>
          {signedIn && <button onClick={onSignOut}>Sign out</button>}
        </nav>
      </div>
    </header>
  );
}
