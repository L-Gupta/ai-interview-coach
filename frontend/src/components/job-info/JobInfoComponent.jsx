import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { startInterview, uploadResume } from '../../api';

export default function JobInfoComponent({ onUnauthorized }) {
  const [resume, setResume] = useState(null);
  const [resumeId, setResumeId] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  async function handleSubmit(event) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const jobRole = fields.get('job_role').trim();
    if (!jobRole || !resume) return;

    setBusy(true);
    setError('');
    try {
      let uploadedId = resumeId;
      if (!uploadedId) {
        const uploaded = await uploadResume(resume);
        uploadedId = uploaded.resume_id;
        if (!uploadedId) throw new Error('The résumé could not be processed. Please select another file.');
        setResumeId(uploadedId);
      }
      const session = await startInterview({
        resume_id: uploadedId,
        job_role: jobRole,
        allow_model_feedback: fields.has('allow_model_feedback'),
      });
      navigate(`/interview/${session.session_id}`);
    } catch (failure) {
      if (failure.status === 401) onUnauthorized();
      else setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="practice-panel">
      <h2>Set up your practice interview</h2>
      <form className="practice-form" onSubmit={handleSubmit}>
        <label>
          Job role
          <input disabled={busy} name="job_role" placeholder="Software Engineer" maxLength={160} required />
        </label>
        <label>
          Résumé (PDF or DOCX)
          <input type="file" accept=".pdf,.docx" disabled={busy} required onChange={(event) => {
            setResume(event.target.files[0] || null);
            setResumeId(null);
          }} />
        </label>
        <label className="consent">
          <input type="checkbox" disabled={busy} name="allow_model_feedback" />
          <span>Get Gemini feedback. This sends your answers and parsed résumé text to Google Gemini for analysis.</span>
        </label>
        {error && <p role="alert">{error}</p>}
        <button type="submit" disabled={busy}>{busy ? 'Starting…' : 'Start interview'}</button>
      </form>
    </section>
  );
}
