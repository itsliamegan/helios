from collections.abc import Iterable
from wsgiref.types import StartResponse, WSGIEnvironment

import helios.app
from helios.http.error import HTTPError

from .adapt import RequestAdapter, ResponseAdapter


class Application(helios.app.Application):
	"""An application served over WSGI.

	A request that cannot be adapted, such as one with an invalid `Host`
	header or oversized form data, gets its error response without reaching
	the application.
	"""

	def __call__(
		self,
		environment: WSGIEnvironment,
		start_response: StartResponse,
	) -> Iterable[bytes]:
		config = self.container.get(helios.app.Config)
		try:
			request = RequestAdapter(environment, config.max_content_length).adapt()
		except HTTPError as error:
			response = self.rescues.render(error)
		else:
			response = self.handle(request)
		return ResponseAdapter(response, start_response).adapt()
