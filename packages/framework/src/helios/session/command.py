from pathlib import Path
import shutil

from helios.console.command import Command
import helios.database
from helios.database.migration import MigrationError, Migrations

MIGRATION_FILE = Path(Path(__file__).parent, "skeleton", "create_sessions.sql")


class MakeMigration(Command):
	"""Write the migration that creates the session table."""

	name = "sessions:migration"

	def run(self):
		container = self.application.container
		if not container.bound(helios.database.Config):
			self.fail("the application has no database configuration")
		config = container.get(helios.database.Config)
		try:
			migrations = Migrations.load(config.migrations)
		except MigrationError as error:
			self.fail(str(error))

		path = Path(
			config.migrations,
			f"{migrations.latest + 1:04d}_create_sessions.sql",
		)
		shutil.copyfile(MIGRATION_FILE, path)
		self.logger.info(f"create  {path}")
