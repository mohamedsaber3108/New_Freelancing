# Local CI

Run these from the repository root with the project venv (Python 3.12, `backend/requirements/test.txt`
plus `production.txt` for step 7). Every step must pass before a PR is opened.

```bash
PY=<venv>/bin/python
$PY -m pytest backend -q -p no:cacheprovider --rootdir backend -c backend/pytest.ini
$PY -m flake8 backend/apps backend/config --config backend/setup.cfg
$PY -m black --check --config backend/pyproject.toml backend/apps backend/config backend/tests
$PY -m isort --check-only --settings-path backend backend/apps backend/config
```

From `backend/`:

```bash
$PY manage.py makemigrations --check --dry-run --settings=config.settings.test
<venv>/bin/bandit -q -ll -r apps config -x tests
```

## 7. Deploy check (production settings)

Needs `backend/requirements/production.txt` installed. Use a dummy `SECRET_KEY` of at least 50
characters. No real secret is needed and nothing connects to a database or Redis.

```bash
SECRET_KEY=dummy-check-key-0123456789-abcdefghijklmnopqrstuvwxyz-ABCDEFGHIJ $PY manage.py check --deploy --settings=config.settings.production
```

Pass condition: exit code 0 and no `security.W*` or `ERROR` lines. The output lists
`drf_spectacular.W001/W002` schema notes (untyped serializer methods, views without a serializer).
These are known API-doc gaps, not deploy-security findings.

## Frontend (only when `src/` changed)

```bash
npx tsc --noEmit
npm run lint:ci
VITE_USE_REAL_API=true npx vite build
npm run test:guard
```
