# Task Manager

A Django application for creating, assigning and completing team tasks.

## Run locally

Use Python 3.12 or newer. Generate a new development secret for your shell.
Keep the secret out of version control.

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:DJANGO_SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(48))"
$env:DJANGO_DEBUG = "1"
```

### POSIX shells

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
export DJANGO_DEBUG=1
```

### Initialize and start

```sh
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/catalog/ and sign in. Add a task type from the
**Task types** page and create employee accounts from **Workers** or Django admin.
Positions are optional. Existing position assignments, including the old
Unspecified entry, are preserved when upgrading.

Any signed-in employee can view and create tasks. Authors and users with the
applicable Django permission can edit or delete tasks. Only current assignees
can change completion status. Older tasks have no recorded author, so editing
and deleting them requires the applicable Django permission. Staff with the
applicable catalog permission can manage positions and task types.

For deployment, provide a persistent secret from the environment, leave
`DJANGO_DEBUG` unset and set `DJANGO_ALLOWED_HOSTS` to a comma-separated list.

## Checks

```sh
python manage.py test
python -m pip install flake8
python -m flake8
```
