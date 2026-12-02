class InvalidKeyError(ValueError):
	"""Raised when a key breaks the bucket's key rules."""

	def __init__(self, key: str):
		super().__init__(f"invalid key {key!r}")


class KeyNotFoundError(LookupError):
	"""Raised when a bucket has no content under a key."""

	def __init__(self, key: str):
		super().__init__(f"key not found: {key}")


class DriverError(RuntimeError):
	"""Raised when a driver's storage fails."""

	def __init__(self, operation: str, error: Exception):
		super().__init__(f"storage {operation} failed: {error}")
