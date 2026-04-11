# Company Knowledge Assistant

## Development Setup

This repository uses pre-commit hooks for formatting, linting, type checks, and security checks.
All contributors should install hooks before making commits.

### 1. Install dependencies with uv

On macOS/Linux:

	cd backend
	uv sync --extra dev --extra test

### 2. Install pre-commit hooks (required)

From backend directory:

	uv run pre-commit install --install-hooks

This installs the Git hook in .git/hooks/pre-commit so checks run automatically on each commit.

### 3. Run hooks manually before push

From repository root:

	cd backend && uv run pre-commit run --all-files

### 4. Run tests

From repository root:

	cd backend && uv run pytest -q

## CI Alignment

CI runs the same checks as pre-commit.
If pre-commit passes locally, CI should be much less likely to fail.

## Quick Contributor Checklist

- Install development and test dependencies.
- Install pre-commit hooks once after cloning.
- Run pre-commit on all files before opening a pull request.

```bash
psql -h 127.0.0.1 -p 5432 -U postgres -d postgres -c "CREATE DATABASE company_knowledge_assistant;"

psql -h 127.0.0.1 -p 5432 -U postgres -d company_knowledge_assistant -f init-db/init.sql
```