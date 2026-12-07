# AI Interview Coach

Practice answering role-relevant interview questions and review evidence-linked feedback. The active workflow uses typed answers, an uploaded PDF or DOCX résumé, and an authenticated React and FastAPI application.

## Run locally

Use Docker Compose to start the frontend, backend, and PostgreSQL.

```sh
cp .env.example .env
docker compose up --build
```

Set a strong, unique `SECRET_KEY` in `.env` before sharing an instance. Open the frontend at <http://localhost:1500> and the API documentation at <http://localhost:1600/docs>.

For local development without Docker, install the backend requirements with Python 3.12 and start the API with SQLite. In a separate terminal, run the frontend with Node.js 20 or newer.

```sh
cd backend
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

```sh
cd frontend
npm ci
npm start
```

## Practice workflow

1. Create an account or sign in. Choose a role and upload a PDF or DOCX with selectable text.
2. Answer the questions in order. The interview covers experience, problem solving, collaboration, and role knowledge, then asks one follow-up.
3. Review your feedback after each answer. Open the private report at the end to revisit your answers and feedback, including when you finish early.

Practice works locally with self-review prompts by default. To offer model feedback, configure `GEMINI_COACHING_MODEL` and `GEMINI_API_KEY` on the server. Select a Gemini model that supports JSON structured output. Users opt in per session before sending the target role, question, answer, and bounded text from the résumé to Google Gemini. [Gemini structured output documentation](https://ai.google.dev/gemini-api/docs/structured-output)

The rubric covers relevance, specificity, and reasoning. Each displayed criterion cites exact answer text. Résumé consistency checks distinguish supported, contradicted, not mentioned, and insufficient evidence. Feedback is for practice. A quote establishes where text came from, while its interpretation still depends on the model.

## API and storage

The mounted API lives under `/api/v1`. Register or log in under `/auth`, upload a document with `POST /file/upload-resume`, then `POST /interview/start` with the returned résumé ID and the role. For each session, use `GET /question`, `POST /answer` with form fields, `GET /status`, `POST /end`, and `GET /report` under `/interview/{session_id}`. Use bearer authentication for owner-bound routes. Refer to the generated API docs for request formats.

Résumé files are stored on the server and answer text and feedback in the database. Keep both stores private and set a retention policy appropriate for your deployment. The active practice workflow uses answer text. Earlier audio, video, and LangGraph modules remain in the repository for reference.

See the [research and evaluation notes](docs/evidence-grounded-coaching.md) for baseline findings, methods, quantitative results, and benchmark instructions.

## Contributing

Contributions are welcome through feature branches and pull requests. Follow PEP 8 for Python code and add regression tests for new behavior.

## Acknowledgments

- **Internship Supervisor**: Mr. Ashish at Webuters Pvt. Ltd.
- **FER Library**: Facial emotion recognition by Justin Shenk
- **Librosa**: Audio analysis framework
- **Deepgram**: Speech-to-text and text-to-speech APIs
- **Google AI Studio**: Gemini API for LLM capabilities
- **Pinecone**: Vector database for semantic search
- **LangChain**: Agent framework for intelligent systems

---
