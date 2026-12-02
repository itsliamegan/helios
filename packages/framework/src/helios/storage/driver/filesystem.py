from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

from ..error import DriverError, KeyNotFoundError
from .driver import Driver


class Driver(Driver):
	"""Stores each key as a path under a directory.

	The directory is created when the driver is built. A key's folders are
	created when it is stored, and they remain after it is deleted. One key
	cannot be both a file and another key's folder, so using such a key raises
	`DriverError`. Files whose names start with `.` are not keys.
	"""

	def __init__(self, directory: Path):
		directory.mkdir(parents=True, exist_ok=True)

		self.directory = directory

	def put(self, key: str, content: bytes):
		path = Path(self.directory, key)
		try:
			path.parent.mkdir(parents=True, exist_ok=True)
			with NamedTemporaryFile(
				dir=path.parent,
				prefix=".",
				delete=False,
			) as file:
				temporary = Path(file.name)
				try:
					file.write(content)
					# Closing the file writes out its content before the rename.
					file.close()
					temporary.replace(path)
				finally:
					temporary.unlink(missing_ok=True)
		except OSError as error:
			raise DriverError("put", error) from error

	def get(self, key: str) -> bytes:
		try:
			return Path(self.directory, key).read_bytes()
		except FileNotFoundError as error:
			raise KeyNotFoundError(key) from error
		except OSError as error:
			raise DriverError("get", error) from error

	def delete(self, key: str):
		try:
			Path(self.directory, key).unlink(missing_ok=True)
		except OSError as error:
			raise DriverError("delete", error) from error

	def keys(self, prefix: str) -> list[str]:
		keys = []
		try:
			# Without `on_error`, the walk skips a folder it cannot read.
			for folder, _, files in self.directory.walk(on_error=self.refuse):
				for file in files:
					if not file.startswith("."):
						path = Path(folder, file).relative_to(self.directory)
						if path.as_posix().startswith(prefix):
							keys.append(path.as_posix())
		except OSError as error:
			raise DriverError("listing", error) from error
		return sorted(keys)

	def refuse(self, error: OSError):
		raise error


@dataclass
class Config:
	directory: Path
