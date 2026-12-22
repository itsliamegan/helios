from helios.database import Registry

from app.user import User

__all__ = [
	"User",
	"registry",
]


def registry() -> Registry:
	registry = Registry()

	registry.model(User)

	return registry
