from collections.abc import Iterable
from dataclasses import dataclass
from typing import Self
import unicodedata
from urllib.parse import quote

from werkzeug.http import dump_options_header

from helios.url import URL

from . import sse
from .body import Body, Buffered, Stream
from .cookie import Cookies
from .header import Headers
from .status import Status


@dataclass(init=False)
class Response:
	"""An outgoing HTTP response."""

	status: Status
	headers: Headers
	cookies: Cookies
	body: Body

	def __init__(
		self,
		status: Status = Status.OK,
		headers: Headers | None = None,
		cookies: Cookies | None = None,
		body: Body | None = None,
	):
		self.status = status
		self.headers = headers or Headers()
		self.cookies = cookies or Cookies()
		self.body = body or Buffered()

	@classmethod
	def empty(cls, status: Status = Status.NO_CONTENT) -> Self:
		return cls(status)

	@classmethod
	def text(cls, text: str, status: Status = Status.OK) -> Self:
		return cls(status, Headers({"Content-Type": "text/plain"}), body=Buffered(text))

	@classmethod
	def html(cls, html: str, status: Status = Status.OK) -> Self:
		return cls(status, Headers({"Content-Type": "text/html"}), body=Buffered(html))

	@classmethod
	def file(
		cls,
		content: bytes,
		filename: str,
		content_type: str,
		inline: bool = False,
	) -> Self:
		"""Build a response that sends `content` as a file named `filename`.

		The browser displays the file when `inline` is true and downloads it
		otherwise. It never substitutes a content type of its own.
		"""

		try:
			filename.encode("ascii")
		except UnicodeEncodeError:
			# Browsers that understand `filename*` prefer it, so `filename` only
			# needs to be a readable ASCII stand-in.
			fallback = unicodedata.normalize("NFKD", filename)
			fallback = fallback.encode("ascii", "ignore").decode("ascii")
			# The safe characters are RFC 5987's attr-chars.
			encoded = quote(filename, safe="!#$&+-.^_`|~")
			names = {"filename": fallback, "filename*": f"UTF-8''{encoded}"}
		else:
			names = {"filename": filename}

		disposition = "inline" if inline else "attachment"
		return cls(
			Status.OK,
			Headers(
				{
					"Content-Type": content_type,
					"Content-Disposition": dump_options_header(disposition, names),
					"Content-Length": str(len(content)),
					"X-Content-Type-Options": "nosniff",
				}
			),
			body=Buffered(content),
		)

	@classmethod
	def redirect(cls, url: URL) -> Self:
		return cls(Status.FOUND, Headers({"Location": str(url)}))

	@classmethod
	def stream(
		cls,
		chunks: Iterable[bytes],
		content_type: str,
		status: Status = Status.OK,
	) -> Self:
		"""Build a response that sends each chunk as the iterable produces it."""

		return cls(status, Headers({"Content-Type": content_type}), body=Stream(chunks))

	@classmethod
	def events(cls, items: Iterable[sse.Event | sse.Comment]) -> Self:
		"""Build a response that streams server-sent events."""

		response = cls.stream(
			sse.Events(items).encode(), "text/event-stream; charset=utf-8"
		)
		response.headers["Cache-Control"] = "no-cache"
		return response
