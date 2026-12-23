# backend/file/

## Purpose
Résumé upload and text extraction. Only two modules are in use.

## Contents
- `__init__.py`: package marker.
- `agentic_file_router.py`: in use, despite the name. Upload, status and recheck endpoints under
  `/api/v1/file`.
- `resume_text.py`: in use. `load_resume_text` reads PDF or DOCX within fixed limits, and says
  whether it read everything.
- `test_resume_text.py`: automated tests for extraction and upload.
- `agentic_file_controller.py`: unused. Ran the earlier parse, chunk and embed pipeline.
- `agentic_file_parse.py`: unused. Parsing with an agent.
- `agentic_file_chunk.py`: unused. Splitting with an agent.
- `agentic_file_embed.py`: unused. Embeddings with an agent.
- `file_pinecone.py`: unused. Pinecone storage and search.
- `file_upload.py`: unused. The earlier way to save uploads.
- `test_file_module.py`: older manual script for the unused modules.

## How it fits in
Files are saved under `UPLOAD_DIR` with a random name. `api/v1/interview.py` reads them again for
each rated answer.

## Gotchas
- Scanned PDFs without selectable text are rejected.
- If only part of a résumé was read, the feedback must not claim that something is missing from
  it.
