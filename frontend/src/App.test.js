import { fireEvent, render, screen } from '@testing-library/react';
import App from './App';

const fetchBeforeTests = global.fetch;

function respond(body, status = 200) {
  return Promise.resolve({ ok: status < 400, status, json: async () => body });
}

beforeEach(() => {
  sessionStorage.clear();
  window.history.replaceState({}, '', '/');
  global.fetch = jest.fn();
});

afterEach(() => {
  global.fetch = fetchBeforeTests;
});

test('home starts the authenticated practice flow', () => {
  render(<App />);
  expect(screen.getByRole('heading', { name: 'Welcome to AI Interview Coach' })).toBeInTheDocument();
  fireEvent.click(screen.getByRole('link', { name: 'Get Started' }));
  expect(screen.getByRole('heading', { name: 'Sign in to practice' })).toBeInTheDocument();
});

test('signs in, uploads a résumé, submits a text answer and renders the evidence report', async () => {
  const question = {
    question_number: 1,
    question_text: 'Describe a project relevant to this role.',
    competency: 'experience',
    session_id: 'practice-session',
  };
  const answer = 'I compared cache hit rates over two weeks.';
  const assessment = {
    status: 'assessed',
    rubric: [{ criterion: 'specificity', level: 'demonstrated', evidence: answer }],
    claims: [{ claim: 'cache hit rates', status: 'not_mentioned', evidence: '' }],
  };

  global.fetch
    .mockImplementationOnce(() => respond({ access_token: 'test-token' }))
    .mockImplementationOnce(() => respond({ resume_id: 'server-resume-id' }))
    .mockImplementationOnce(() => respond({ session_id: question.session_id }))
    .mockImplementationOnce(() => respond(question))
    .mockImplementationOnce(() => respond({ analysis: { assessment }, interview_complete: false }))
    .mockImplementationOnce(() => respond({ status: 'completed' }))
    .mockImplementationOnce(() => respond({
      status: 'completed',
      job_role: 'Software Engineer',
      turns: [{ competency: 'experience', text: question.question_text, assessment, answer_text: answer }],
    }));

  window.history.replaceState({}, '', '/job-info');
  render(<App />);
  fireEvent.change(screen.getByLabelText('Username'), { target: { value: 'tester' } });
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'test-password' } });
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));

  await screen.findByRole('heading', { name: 'Set up your practice interview' });
  const resumeFile = new File(['synthetic résumé'], 'resume.pdf', { type: 'application/pdf' });
  fireEvent.change(screen.getByLabelText('Job role'), { target: { value: 'Software Engineer' } });
  fireEvent.change(screen.getByLabelText('Résumé (PDF or DOCX)'), { target: { files: [resumeFile] } });
  const consent = screen.getByRole('checkbox', { name: /Gemini feedback/i });
  expect(consent).not.toBeChecked();
  fireEvent.click(consent);
  fireEvent.click(screen.getByRole('button', { name: 'Start interview' }));

  await screen.findByRole('heading', { name: question.question_text });
  const [uploadUrl, upload] = global.fetch.mock.calls[1];
  expect(uploadUrl).toMatch(/\/api\/v1\/file\/upload-resume$/);
  expect(upload.headers).toEqual({ Authorization: 'Bearer test-token' });
  expect(upload.body.get('file')).toEqual(resumeFile);
  expect(JSON.parse(global.fetch.mock.calls[2][1].body)).toEqual({
    resume_id: 'server-resume-id',
    job_role: 'Software Engineer',
    allow_model_feedback: true,
  });

  fireEvent.change(screen.getByLabelText('Your answer'), { target: { value: answer } });
  fireEvent.click(screen.getByRole('button', { name: 'Submit answer' }));

  expect(await screen.findByText('Not mentioned in résumé')).toBeInTheDocument();
  expect(screen.getByText(answer, { selector: "blockquote" })).toBeInTheDocument();
  const [answerUrl, submission] = global.fetch.mock.calls[4];
  expect(answerUrl).toMatch(/\/api\/v1\/interview\/practice-session\/answer$/);
  expect(Object.fromEntries(submission.body.entries())).toEqual({
    question_number: '1',
    question_text: question.question_text,
    answer_text: answer,
  });

  fireEvent.click(screen.getByRole('button', { name: 'Finish practice' }));
  expect(await screen.findByText('Software Engineer · completed')).toBeInTheDocument();
  expect(screen.getByText(answer, { selector: "blockquote" })).toBeInTheDocument();
  expect(screen.getByText("Your answer", { selector: "summary" })).toBeInTheDocument();
});

test('retries starting after a server error without reuploading the résumé or enabling Gemini', async () => {
  sessionStorage.setItem('access_token', 'test-token');
  window.history.replaceState({}, '', '/job-info');
  global.fetch
    .mockImplementationOnce(() => respond({ resume_id: 'server-resume-id' }))
    .mockImplementationOnce(() => respond({ detail: 'internal server details' }, 503))
    .mockImplementationOnce(() => respond({ session_id: 'practice-session' }))
    .mockImplementationOnce(() => respond({
      question_number: 1,
      competency: 'experience',
      question_text: 'Describe a project relevant to this role.',
    }));

  render(<App />);
  fireEvent.change(screen.getByLabelText('Job role'), { target: { value: 'Software Engineer' } });
  fireEvent.change(screen.getByLabelText('Résumé (PDF or DOCX)'), {
    target: { files: [new File(['synthetic résumé'], 'resume.pdf')] },
  });
  fireEvent.click(screen.getByRole('button', { name: 'Start interview' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('Please try again.');
  fireEvent.click(screen.getByRole('button', { name: 'Start interview' }));

  await screen.findByRole('heading', { name: 'Describe a project relevant to this role.' });
  expect(global.fetch.mock.calls[2][0]).toMatch(/\/api\/v1\/interview\/start$/);
  expect(JSON.parse(global.fetch.mock.calls[2][1].body)).toEqual({
    resume_id: 'server-resume-id',
    job_role: 'Software Engineer',
    allow_model_feedback: false,
  });
});
