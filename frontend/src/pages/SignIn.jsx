import { useState } from 'react';
import { login, register } from '../api';

export default function SignIn({ onSignIn }) {
  const [creating, setCreating] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function handleSubmit(event) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const credentials = { username: fields.get('username').trim(), password: fields.get('password') };
    setBusy(true);
    setError('');
    try {
      if (creating) await register({ ...credentials, email: fields.get('email').trim() });
      await login(credentials);
      onSignIn();
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="practice-panel">
      <h2>{creating ? 'Create an account' : 'Sign in to practice'}</h2>
      <form className="practice-form" onSubmit={handleSubmit}>
        {creating && (
          <label>Email<input name="email" type="email" autoComplete="email" required /></label>
        )}
        <label>Username<input name="username" autoComplete="username" minLength={3} maxLength={50} required /></label>
        <label>
          Password
          <input name="password" type="password" autoComplete={creating ? 'new-password' : 'current-password'}
            minLength={creating ? 8 : undefined} required />
        </label>
        {error && <p role="alert">{error}</p>}
        <button type="submit" disabled={busy}>
          {busy ? 'Please wait…' : creating ? 'Create account' : 'Sign in'}
        </button>
        <button type="button" className="secondary-button" disabled={busy} onClick={() => {
          setCreating(!creating);
          setError('');
        }}>
          {creating ? 'Use an existing account' : 'Create an account'}
        </button>
      </form>
    </section>
  );
}
