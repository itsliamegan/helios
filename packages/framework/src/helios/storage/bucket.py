import re

from .driver import Driver
from .error import InvalidKeyError

SEGMENT = r"[A-Za-z0-9_-][A-Za-z0-9._-]*"
KEY = re.compile(rf"{SEGMENT}(/{SEGMENT})*")


class Bucket:
	"""Stores opaque blobs of content each identified by a unique key.

	A `key` is one or more segments separated by `/`. A segment is made of ASCII
	letters, digits, `.`, `_`, and `-`, and does not start with `.`. Any other
	`key` raises `InvalidKeyError` before it reaches the driver.
	"""

	def __init__(self, driver: Driver):
		self.driver = driver

	def get(self, key: str) -> bytes:
		self.check_key(key)
		return self.driver.get(key)

	def put(self, key: str, content: bytes):
		self.check_key(key)
		self.driver.put(key, content)

	def delete(self, key: str):
		self.check_key(key)
		self.driver.delete(key)

	def keys(self, prefix: str = "") -> list[str]:
		return self.driver.keys(prefix)

	def check_key(self, key: str):
		if KEY.fullmatch(key) is None:
			raise InvalidKeyError(key)
