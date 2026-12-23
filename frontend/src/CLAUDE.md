# frontend/src/

## Purpose
Application source.

## Contents
- `App.jsx`: routes, and signing out when the login expires.
- `api.js`: every backend call, and the stored login token.
- `App.test.js`: tests of the main flow with a fake backend.
- `index.js`: starts React.
- `index.css`: global styles.
- `App.css`: app styles.
- `setupTests.js`: test setup.
- `reportWebVitals.js`: from the Create React App template.
- `components/`: parts of each screen.
- `pages/`: sign-in, and an unused upload page.

## How it fits in
Components call `api.js`, never `fetch` directly. Only unused files break this rule.
