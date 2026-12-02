from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import magic


@dataclass(init=False)
class Files:
	"""A request's uploaded files by input name."""

	items: dict[str, list[File]]

	def __init__(self, items: Mapping[str, File | Sequence[File]] | None = None):
		self.items = {}
		for name, value in (items or {}).items():
			self.items[name] = [value] if isinstance(value, File) else list(value)

	def first(self, name: str) -> File | None:
		files = self.items.get(name)
		if files:
			return files[0]
		else:
			return None

	def all(self, name: str) -> list[File]:
		return list(self.items.get(name, []))

	def __contains__(self, name: object) -> bool:
		return name in self.items


@dataclass(init=False)
class File:
	"""An uploaded file including its name, contents, and file type.

	`content_type` is detected from `content` alone. The type the browser sent
	is not kept.
	"""

	content: bytes
	filename: str
	content_type: str

	def __init__(self, content: bytes, filename: str):
		self.content = content
		self.filename = filename
		self.content_type = magic.from_buffer(content, mime=True)
