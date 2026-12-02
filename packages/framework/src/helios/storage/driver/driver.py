from abc import ABC, abstractmethod


class Driver(ABC):
	"""Stores opaque blobs of content each identified by a unique key.

	A driver uses each key as given. Any failure other than a missing key raises
	`DriverError`.
	"""

	@abstractmethod
	def get(self, key: str) -> bytes:
		"""Return the content associated with the key.

		Raise `KeyNotFoundError` when the key does not exist.
		"""

	@abstractmethod
	def put(self, key: str, content: bytes):
		"""Store the content at the key.

		If content already exists at the key, replace it.
		"""

	@abstractmethod
	def delete(self, key: str):
		"""Remove the content associated with the key.

		If there is no content at the key, do nothing.
		"""

	@abstractmethod
	def keys(self, prefix: str) -> list[str]:
		"""Return the keys that start with the prefix.

		The keys are sorted by Unicode code point.
		"""
