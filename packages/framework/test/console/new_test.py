from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from luna.test.assertion import assert_eq, assert_raises

import helios.app
from helios.app import Application
import helios.auth.command
from helios.console.new import New
from helios.console.program import Program
from helios.routing import Router
import helios.session.command


def test_writes_skeleton_tree():
	with TemporaryDirectory() as directory:
		application = Path(directory, "app")

		New(directory=application).run()

		files = []
		for path in application.rglob("*"):
			if path.is_file():
				files.append(path.relative_to(application).as_posix())
		assert_eq(
			sorted(files),
			[
				".gitignore",
				"app/__init__.py",
				"app/assets/scripts/main.js",
				"app/assets/styles/main.css",
				"app/config.py",
				"app/http/__init__.py",
				"app/http/home.py",
				"app/user.py",
				"app/views/home.html",
				"app/wsgi.py",
				"bin/helios",
				"database/migrations/0001_create_sessions.sql",
				"database/migrations/0002_create_users.sql",
				"package.json",
				"pyproject.toml",
			],
		)
		assert_eq(list(Path(application, "data").iterdir()), [])
		assert_eq(list(Path(application, "public").iterdir()), [])


def test_writes_migrations():
	with TemporaryDirectory() as directory:
		application = Path(directory, "app")

		New(directory=application).run()

		migrations = Path(application, "database", "migrations")
		sessions = Path(migrations, "0001_create_sessions.sql").read_text()
		users = Path(migrations, "0002_create_users.sql").read_text()

	assert_eq(sessions, helios.session.command.MIGRATION_FILE.read_text())
	assert_eq(users, helios.auth.command.MIGRATION_FILE.read_text())


def test_fails_when_directory_exists():
	with TemporaryDirectory() as directory:
		with redirect_stderr(StringIO()), assert_raises(SystemExit) as raised:
			Program.main(["new", directory])

		assert_eq(raised.exception.code, 1)


def test_accepts_application():
	with TemporaryDirectory() as directory:
		application = Path(directory, "app")

		Program.main(
			["new", str(application)], Application(helios.app.Config(), Router([]), [])
		)

		assert_eq(Path(application, "bin", "helios").is_file(), True)
