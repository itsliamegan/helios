from pathlib import Path

import helios.app
import helios.assets.config
from helios.config import Environment
import helios.database
import helios.session
import helios.session.driver.database
from helios.url import URL
import helios.view.config

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = Path(ROOT_DIR, ".env")
BASE_URL = URL.parse("http://localhost:4000")
DATABASE_FILE = Path(ROOT_DIR, "data", "store.sqlite")


def application(environment: Environment) -> helios.app.Config:
	return helios.app.Config(base_url=environment.url("APP_BASE_URL", BASE_URL))


def views(_environment: Environment) -> helios.view.config.Config:
	return helios.view.config.Config(Path(ROOT_DIR, "app", "views"))


def assets(_environment: Environment) -> helios.assets.config.Config:
	return helios.assets.config.Config(
		directory=Path(ROOT_DIR, "app", "assets"),
		output=Path(ROOT_DIR, "public", "assets"),
		scripts=["main"],
		styles=["main"],
		fonts=[],
	)


def database(environment: Environment) -> helios.database.Config:
	return helios.database.Config(
		environment.path("APP_DATABASE_FILE", DATABASE_FILE),
		migrations=Path(ROOT_DIR, "database", "migrations"),
	)


def session(environment: Environment) -> helios.session.Config:
	base_url = environment.url("APP_BASE_URL", BASE_URL)
	return helios.session.Config(
		helios.session.driver.database.Config(),
		secure=base_url.scheme == "https",
	)
