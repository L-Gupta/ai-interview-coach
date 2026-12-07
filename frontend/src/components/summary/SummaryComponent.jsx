import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { getInterviewReport } from '../../api';
import AnalysisComponent, { displayLabel } from '../interview/AnalysisComponent';

export default function SummaryComponent({ onUnauthorized }) {
  const { sessionId } = useParams();
  const [report, setReport] = useState(null);
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    getInterviewReport(sessionId, controller.signal).then(setReport).catch((failure) => {
      if (controller.signal.aborted) return;
      if (failure.status === 401) onUnauthorized();
      else setError(failure.message);
    });
    return () => controller.abort();
  }, [sessionId, onUnauthorized, attempt]);

  function retry() {
    setError('');
    setAttempt((previous) => previous + 1);
  }

  return (
    <section className="practice-panel">
      <h2>Practice report</h2>
      {error && <><p role="alert">{error}</p><button onClick={retry}>Retry loading report</button></>}
      {!error && !report && <p role="status">Loading report…</p>}
      {report && (
        <>
          <p>{report.job_role} · {displayLabel(report.status)}</p>
          {!report.turns?.length && <p>No practice answers were recorded.</p>}
          {report.turns?.map((turn, index) => (
            <article className="practice-turn" key={turn.question_number || index}>
              <p className="question-focus">Question {turn.question_number || index + 1} · {displayLabel(turn.competency)}</p>
              <h3>{turn.text}</h3>
              {turn.answer_text && (
                <details>
                  <summary>Your answer</summary>
                  <p>{turn.answer_text}</p>
                </details>
              )}
              <AnalysisComponent assessment={turn.assessment} />
            </article>
          ))}
          <Link to="/job-info">Start another practice interview</Link>
        </>
      )}
    </section>
  );
}
