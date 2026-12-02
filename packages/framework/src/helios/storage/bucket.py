import re

from .driver import Driver
from .error import InvalidKeyError

SEGMENT = r"[A-Za-z0-9_-][A-Za-z0-9._-]*"
KEY = re.compile(rf"{SEGMENT}(/{SEGMENT})*")


class Bucket:
	"""Stores content under keys.

	A `key` is one or more segments separated by `/`. A segment is made of ASCII
	letters, digits, `.`, `_`, and `-`, and does not start with `.`. Any other
	`key` raises `InvalidKeyError` before it reaches the driver. `keys` returns
	names as the driver stores them, including names that break these rules.
	"""

	def __init__(self, driver: Driver):
		self.driver = driver

	def put(self, key: str, content: bytes):
		self.require_valid(key)
		self.driver.put(key, content)

	def get(self, key: str) -> bytes:
		self.require_valid(key)
		return self.driver.get(key)

	def delete(self, key: str):
		self.require_valid(key)
		self.driver.delete(key)

	def keys(self, prefix: str = "") -> list[str]:
		return self.driver.keys(prefix)

	def require_valid(self, key: str):
		if KEY.fullmatch(key) is None:
			raise InvalidKeyError(key)
