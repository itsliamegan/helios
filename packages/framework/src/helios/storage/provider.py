from collections.abc import Mapping

from helios.app import Container, Provider

from .bucket import Bucket
from .driver import Driver, filesystem, s3


class Provider(Provider):
	"""Provides each bucket by its type.

	Buckets and their drivers are built while registering, so a bucket that
	cannot be built stops the application from starting.
	"""

	def __init__(self, buckets: Mapping[type[Bucket], filesystem.Config | s3.Config]):
		self.buckets = buckets

	def register(self, container: Container):
		for bucket_type, config in self.buckets.items():
			container.instance(bucket_type, bucket_type(self.driver(config)))

	def driver(self, config: filesystem.Config | s3.Config) -> Driver:
		match config:
			case filesystem.Config():
				return filesystem.Driver(config.directory)
			case s3.Config():
				return s3.Driver(
					endpoint=config.endpoint,
					access_key_id=config.access_key_id,
					secret_access_key=config.secret_access_key,
					bucket=config.bucket,
					timeout=config.timeout,
					attempts=config.attempts,
					region=config.region,
				)
