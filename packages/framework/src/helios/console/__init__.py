from luna.cli import Program

import helios.assets.command
import helios.auth.command
import helios.database.migration.command
import helios.session.command
import helios.wsgi.command

from .new import New

__all__ = ["Helios", "New", "Program"]


class Helios(Program):
	name = "helios"
	commands = (New,)


class Program(Program):
	name = "helios"
	commands = (
		helios.wsgi.command.Serve,
		helios.assets.command.Compile,
		helios.database.migration.command.Migrate,
		helios.database.migration.command.Status,
		helios.session.command.MakeMigration,
		helios.auth.command.MakeMigration,
	)
