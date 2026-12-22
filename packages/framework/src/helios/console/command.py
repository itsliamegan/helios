from pathlib import Path
from typing import Any, cast

import luna.cli

from helios.app import Application


class Command(luna.cli.Command, abstract=True):
	"""Runs against the application that `Program.main` passes it, if any."""

	def __init__(self, *extra: object, **values: Any):
		super().__init__(**values)
		self._application = cast(Application | None, extra[0] if extra else None)

	@property
	def application(self) -> Application:
		if self._application is None:
			self.fail(f"no application in {Path.cwd()}")
		return self._application
