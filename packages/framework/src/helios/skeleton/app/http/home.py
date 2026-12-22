from helios.app import Context
from helios.http import Request, Response
from helios.view.views import Views


def show(request: Request, context: Context) -> Response:
	views = context.get(Views)

	return views.render("home")
