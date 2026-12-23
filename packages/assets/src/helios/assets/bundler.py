from dataclasses import dataclass
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from .error import BundlerNotFoundError, CompileError
from .manifest import Manifest


@dataclass
class Bundler:
	"""Compiles a project's assets using esbuild.

	esbuild must be installed in the project's node_modules.
	"""

	root: Path

	def compile(
		self,
		source: Path,
		output: Path,
		scripts: list[str],
		styles: list[str],
		fonts: list[str],
		*,
		minify: bool,
		sourcemap: bool,
	) -> Compiled:
		if output.exists():
			shutil.rmtree(output)
		output.mkdir(parents=True)

		if not scripts and not styles and not fonts:
			return Compiled(
				manifest=Manifest(scripts={}, styles={}, fonts={}),
				files=[],
			)

		esbuild = Path(self.root, "node_modules", ".bin", "esbuild")
		if not esbuild.exists():
			raise BundlerNotFoundError(f"esbuild not found: {esbuild}")

		script_entries = {}
		for name in scripts:
			script_entries[Path(source, "scripts", f"{name}.js").resolve()] = name

		style_entries = {}
		for name in styles:
			style_entries[Path(source, "styles", f"{name}.css").resolve()] = name

		font_entries = {}
		for name in fonts:
			font_entries[Path(source, "fonts", f"{name}.woff2").resolve()] = name

		with TemporaryDirectory() as directory:
			metafile = Path(directory, "meta.json")

			command = [str(esbuild)]
			for entry in [*script_entries, *style_entries, *font_entries]:
				command.append(str(entry))
			command.extend(
				[
					"--bundle",
					"--format=esm",
					"--entry-names=[dir]/[name]-[hash]",
					"--asset-names=[dir]/[name]-[hash]",
					"--loader:.woff2=copy",
					f"--outbase={source}",
					f"--outdir={output}",
					f"--metafile={metafile}",
					"--log-level=error",
				]
			)
			if minify:
				command.append("--minify")
			if sourcemap:
				command.append("--sourcemap")

			result = subprocess.run(
				command,
				capture_output=True,
				text=True,
				check=False,
			)
			if result.returncode != 0:
				raise CompileError(result.stderr)

			outputs = json.loads(metafile.read_text())["outputs"]

		manifest = Manifest(scripts={}, styles={}, fonts={})
		files = []
		for key, value in outputs.items():
			# esbuild reports outputs and entry points relative to its working
			# directory, which is the current directory.
			file = Path(key).resolve().relative_to(output.resolve())
			files.append(file)

			if "entryPoint" in value:
				entry = Path(value["entryPoint"]).resolve()

				# esbuild writes a stylesheet imported from a script to a bundle of
				# its own, which would create a file that the bundler doesn't know
				# about. Disallow importing a stylesheet from a script.
				if "cssBundle" in value:
					raise CompileError(f"script imports a stylesheet: {entry}")

				if entry in script_entries:
					for imported in value["imports"]:
						# esbuild leaves a font import handled by the copy loader
						# intact, so a script that imports it passes the build but
						# fails at runtime. Disallow importing a font from script.
						if Path(imported["path"]).suffix == ".woff2":
							raise CompileError(f"script imports a font: {entry}")

					manifest.scripts[script_entries[entry]] = file.as_posix()
				elif entry in style_entries:
					manifest.styles[style_entries[entry]] = file.as_posix()
				else:
					manifest.fonts[font_entries[entry]] = file.as_posix()

		return Compiled(manifest=manifest, files=sorted(files))


@dataclass
class Compiled:
	"""A compile's manifest and the files it wrote.

	The files are relative to the output directory.
	"""

	manifest: Manifest
	files: list[Path]
