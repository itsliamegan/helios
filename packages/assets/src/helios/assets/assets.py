from dataclasses import dataclass

from markupsafe import Markup

from .error import EntryNotFoundError
from .manifest import Manifest


@dataclass
class Assets:
	"""Generates tags used to include assets by their compiled path.

	Paths are prefixed with a constant URL prefix that ends in a slash.
	"""

	manifest: Manifest
	prefix: str

	def script(self, name: str) -> Markup:
		if name not in self.manifest.scripts:
			raise EntryNotFoundError(f"script not found: {name}")

		src = self.prefix + self.manifest.scripts[name]
		return Markup('<script type="module" src="{}"></script>').format(src)

	def style(self, name: str) -> Markup:
		if name not in self.manifest.styles:
			raise EntryNotFoundError(f"style not found: {name}")

		href = self.prefix + self.manifest.styles[name]
		return Markup('<link rel="stylesheet" href="{}">').format(href)

	def font(self, name: str) -> Markup:
		if name not in self.manifest.fonts:
			raise EntryNotFoundError(f"font not found: {name}")

		href = self.prefix + self.manifest.fonts[name]
		return Markup(
			'<link rel="preload" href="{}" as="font" type="font/woff2" crossorigin>'
		).format(href)
