from pathlib import Path
import shutil

from luna.cli import argument

import helios.auth.command
from helios.console.command import Command
import helios.session.command

SKELETON_DIR = Path(Path(__file__).parent.parent, "skeleton")


class New(Command):
	"""Create a new application."""

	name = "new"
	directory: Path = argument(help="where to create the application")

	def run(self):
		try:
			shutil.copytree(
				SKELETON_DIR,
				self.directory,
				ignore=shutil.ignore_patterns(".gitkeep"),
			)
		except FileExistsError:
			self.fail(f"directory already exists: {self.directory}")

		migrations = Path(self.directory, "database", "migrations")
		shutil.copyfile(
			helios.session.command.MIGRATION_FILE,
			Path(migrations, "0001_create_sessions.sql"),
		)
		shutil.copyfile(
			helios.auth.command.MIGRATION_FILE,
			Path(migrations, "0002_create_users.sql"),
		)

		self.logger.info(f"created application in {self.directory}")
