const levelLabels = {
  demonstrated: 'Demonstrated',
  partial: 'Partially demonstrated',
  insufficient_evidence: 'Insufficient evidence',
  not_demonstrated: 'Not demonstrated',
};

const claimLabels = {
  supported: 'Supported by résumé',
  contradicted: 'Contradicted by résumé',
  not_mentioned: 'Not mentioned in résumé',
  insufficient: 'Insufficient résumé evidence',
};

const abstentionMessages = {
  model_disabled: 'Gemini feedback is off for this session.',
  model_unavailable: 'Gemini feedback was unavailable for this answer.',
  invalid_assessment: 'The assessment did not include verifiable evidence for each rubric item.',
  missing_answer: 'There was too little answer content to assess.',
};

export function displayLabel(value) {
  return String(value ?? '').replaceAll('_', ' ');
}

function Evidence({ entries }) {
  const quotes = (Array.isArray(entries) ? entries : [entries])
    .map((entry) => typeof entry === 'string' ? entry : entry?.quote)
    .filter(Boolean);
  return quotes.map((quote, index) => <blockquote key={index}>{quote}</blockquote>);
}

export default function AnalysisComponent({ assessment }) {
  if (!assessment) return <p>Feedback is unavailable for this answer.</p>;

  return (
    <div className="practice-feedback">
      {assessment.status !== 'assessed' && (
        <p>{abstentionMessages[assessment.reason] || 'Feedback is unavailable for this answer.'}</p>
      )}
      {assessment.self_review?.length > 0 && (
        <>
          <h4>Review your answer</h4>
          <ul>{assessment.self_review.map((tip) => <li key={tip}>{tip}</li>)}</ul>
        </>
      )}
      {assessment.rubric?.map(({ criterion, level, evidence, feedback }) => (
        <div key={criterion} className="practice-feedback-item">
          <h4>{displayLabel(criterion)} <span>{levelLabels[level] || displayLabel(level)}</span></h4>
          <Evidence entries={evidence} />
          {feedback && <p>{feedback}</p>}
        </div>
      ))}
      {assessment.claims?.length > 0 && (
        <div>
          <h4>Résumé references</h4>
          {assessment.claims.map(({ claim, status, evidence }, index) => (
            <div key={index} className="practice-feedback-item">
              <p>{claim} <strong>{claimLabels[status] || displayLabel(status)}</strong></p>
              <Evidence entries={evidence} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
