from abc import ABC, abstractmethod


class Driver(ABC):
	"""Stores a bucket's content by key.

	A driver uses each key as given. Any failure other than a missing key raises
	`DriverError`.
	"""

	@abstractmethod
	def put(self, key: str, content: bytes):
		"""Store the content, replacing any content under the key all at once."""

	@abstractmethod
	def get(self, key: str) -> bytes:
		"""Return the content, or raise `KeyNotFoundError` when there is none."""

	@abstractmethod
	def delete(self, key: str):
		"""Remove the content, or do nothing when there is none."""

	@abstractmethod
	def keys(self, prefix: str) -> list[str]:
		"""Return the keys that start with the prefix, in sorted order."""
