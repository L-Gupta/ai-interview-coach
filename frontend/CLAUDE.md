# frontend/

## Purpose
React app, built with Create React App and served by nginx in Docker.

## Contents
- `src/`: application source.
- `public/`: page shell, manifest and icons.
- `package.json`: scripts `start`, `build`, `test`.
- `Dockerfile`: builds the app and serves it with nginx.
- `nginx.conf`: serves on port 1500 and sends every address to the app.
- `.dockerignore`: files left out of the image.
- `.gitignore`: frontend-only ignores.
- `README.md`: the Create React App text.
- `REQUIREMENTS.txt`: a list of dependencies for reading only. npm uses `package.json`.

## Gotchas
- `REACT_APP_API_URL` is fixed at build time. It must be an address the browser can reach.
