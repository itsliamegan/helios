from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

from ..error import DriverError, KeyNotFoundError
from .driver import Driver


class Driver(Driver):
	"""Stores each key as a path under a directory.

	The directory is created when the driver is built. A key's parent
	directories are created when content is stored at it. Just like a typical
	filesystem, a key cannot be both a file and a parent directory of another
	key.

	Keys cannot start with `.`.
	"""

	def __init__(self, directory: Path):
		directory.mkdir(parents=True, exist_ok=True)

		self.directory = directory

	def get(self, key: str) -> bytes:
		try:
			return Path(self.directory, key).read_bytes()
		except FileNotFoundError as error:
			raise KeyNotFoundError(key) from error
		except OSError as error:
			raise DriverError("get", error) from error

	def put(self, key: str, content: bytes):
		path = Path(self.directory, key)
		try:
			path.parent.mkdir(parents=True, exist_ok=True)
			# Write the content to a temporary file and then rename it to the
			# desired path to avoid a partially-written file.
			with NamedTemporaryFile(
				dir=path.parent,
				prefix=".",
				delete=False,
			) as file:
				temporary = Path(file.name)
				try:
					file.write(content)
					# Explicitly close the file to ensure the content is written before
					# renaming.
					file.close()
					temporary.replace(path)
				finally:
					temporary.unlink(missing_ok=True)
		except OSError as error:
			raise DriverError("put", error) from error

	def delete(self, key: str):
		try:
			Path(self.directory, key).unlink(missing_ok=True)
		except OSError as error:
			raise DriverError("delete", error) from error

	def keys(self, prefix: str) -> list[str]:
		keys = []
		try:
			# Pass `on_error` to error on a directory that cannot be read instead
			# of skipping it.
			for directory, _, files in self.directory.walk(on_error=self.refuse):
				for file in files:
					if not file.startswith("."):
						path = Path(directory, file).relative_to(self.directory)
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
