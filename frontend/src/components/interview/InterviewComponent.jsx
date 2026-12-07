import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { endInterview, getNextQuestion, submitAnswer } from '../../api';
import AnalysisComponent, { displayLabel } from './AnalysisComponent';

export default function InterviewComponent({ onUnauthorized }) {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [question, setQuestion] = useState(null);
  const [answer, setAnswer] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [staleQuestion, setStaleQuestion] = useState(false);
  const [busy, setBusy] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const reportPath = `/summary/${sessionId}`;

  useEffect(() => {
    const controller = new AbortController();
    getNextQuestion(sessionId, controller.signal).then(setQuestion).catch((failure) => {
      if (controller.signal.aborted) return;
      if (failure.status === 401) onUnauthorized();
      else if (failure.status === 400 && failure.message === 'Interview session is not active') {
        navigate(reportPath, { replace: true });
      }
      else setError(failure.message);
    });
    return () => controller.abort();
  }, [sessionId, onUnauthorized, attempt, navigate, reportPath]);

  function nextQuestion() {
    setStaleQuestion(false);
    setQuestion(null);
    setResult(null);
    setAnswer('');
    setError('');
    setAttempt((previous) => previous + 1);
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!question || !answer.trim()) return;
    setBusy(true);
    setError('');
    try {
      setResult(await submitAnswer(sessionId, question, answer.trim()));
    } catch (failure) {
      if (failure.status === 401) onUnauthorized();
      else {
        setStaleQuestion(failure.status === 409);
        setError(failure.message);
      }
    } finally {
      setBusy(false);
    }
  }

  async function finish() {
    setBusy(true);
    setError('');
    try {
      if (!result?.interview_complete) await endInterview(sessionId);
      navigate(reportPath);
    } catch (failure) {
      if (failure.status === 401) onUnauthorized();
      else setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="practice-panel">
      <h2>Practice interview</h2>
      {question && (
        <>
          <p className="question-focus">Question {question.question_number} · {displayLabel(question.competency)}</p>
          <h3>{question.question_text}</h3>
          {result ? (
            <section aria-label="Answer feedback">
              <h3>Answer feedback</h3>
              <AnalysisComponent assessment={result.analysis?.assessment} />
              {!result.interview_complete && <button onClick={nextQuestion} disabled={busy}>Next question</button>}
            </section>
          ) : (
            <form className="practice-form" onSubmit={handleSubmit}>
              <label>
                Your answer
                <textarea value={answer} onChange={(event) => setAnswer(event.target.value)} rows={7} maxLength={6000} required />
              </label>
              <button type="submit" disabled={busy || staleQuestion || !answer.trim()}>Submit answer</button>
            </form>
          )}
        </>
      )}
      {!question && !error && <p role="status">Loading question…</p>}
      {error && <p role="alert">{error}</p>}
      {staleQuestion && <button onClick={nextQuestion}>Reload current question</button>}
      {!question && error && <button onClick={nextQuestion}>Retry loading question</button>}
      <button className="secondary-button" onClick={finish} disabled={busy}>
        {result?.interview_complete ? 'View report' : 'Finish practice'}
      </button>
    </section>
  );
}
