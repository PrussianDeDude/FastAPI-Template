# FastAPI template

## Local Build

Requirements:

* Python
* Poetry
* Docker

Install dependencies:
```bash
poetry install --no-root
```

Activate virtual environment
```bash
eval $(poetry env activate)
```

Run Postgres in docker and do migration using this command:

```bash
make docker-env-up
```

Run python application:

```bash
python3 -m src.main
```

## Docker Build


Requirements:

* Docker

Use this command to set up Postgres database with migrations and run application:

```bash
make docker-app-up
```

## Migrations

Do migrations

```bash
make migrate
```

Revert migrations

```bash
make revert
```

Add new migration

```bash
make docker-env-up
alembic revision --autogenerate -m "name of migration"
make docker-env-clean
make docker-env-build
make docker-env-up
```

## Pre-commit

Install pre-commit

```bash
pre-commit install --install-hooks
```

## Running tests

```bash
pytest
```
