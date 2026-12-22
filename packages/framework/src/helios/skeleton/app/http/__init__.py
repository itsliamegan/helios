from helios.routing import Route

from app.http import home

routes = [
	Route.get("/", home.show, name="home"),
]
