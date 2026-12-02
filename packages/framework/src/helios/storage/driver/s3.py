from dataclasses import dataclass
from datetime import timedelta

lazy from boto3 import client
lazy from botocore.config import Config as ClientConfig
lazy from botocore.exceptions import BotoCoreError, ClientError

from helios.url import URL

from ..error import DriverError, KeyNotFoundError
from .driver import Driver


class Driver(Driver):
	"""Stores content in a bucket of an S3-compatible service.

	An invalid `endpoint` raises `ValueError` when the driver is built. Each of
	a request's `attempts` fails when the service makes no progress for
	`timeout`. A transfer that keeps making progress has no time limit, and a
	download that fails partway is not attempted again.
	"""

	def __init__(
		self,
		endpoint: URL,
		access_key_id: str,
		secret_access_key: str,
		bucket: str,
		timeout: timedelta,
		attempts: int,
		region: str = "auto",
	):
		self.bucket = bucket
		self.client = client(
			"s3",
			endpoint_url=str(endpoint),
			aws_access_key_id=access_key_id,
			aws_secret_access_key=secret_access_key,
			region_name=region,
			config=ClientConfig(
				# The connect timeout also limits each wait while sending content.
				connect_timeout=timeout.total_seconds(),
				read_timeout=timeout.total_seconds(),
				retries={"mode": "standard", "total_max_attempts": attempts},
			),
		)

	def put(self, key: str, content: bytes):
		try:
			self.client.put_object(Bucket=self.bucket, Key=key, Body=content)
		except (BotoCoreError, ClientError) as error:
			raise DriverError("put", error) from error

	def get(self, key: str) -> bytes:
		try:
			response = self.client.get_object(Bucket=self.bucket, Key=key)
			return response["Body"].read()
		except self.client.exceptions.NoSuchKey as error:
			raise KeyNotFoundError(key) from error
		except (BotoCoreError, ClientError) as error:
			raise DriverError("get", error) from error

	def delete(self, key: str):
		try:
			self.client.delete_object(Bucket=self.bucket, Key=key)
		except (BotoCoreError, ClientError) as error:
			raise DriverError("delete", error) from error

	def keys(self, prefix: str) -> list[str]:
		keys = []
		try:
			paginator = self.client.get_paginator("list_objects_v2")
			for page in paginator.paginate(Bucket=self.bucket, Prefix=prefix):
				for item in page.get("Contents", []):
					keys.append(item["Key"])
		except (BotoCoreError, ClientError) as error:
			raise DriverError("listing", error) from error
		return sorted(keys)


@dataclass
class Config:
	endpoint: URL
	access_key_id: str
	secret_access_key: str
	bucket: str
	timeout: timedelta
	attempts: int
	region: str = "auto"

	def __repr__(self) -> str:
		return (
			f"Config(endpoint={self.endpoint!r}, "
			f"access_key_id={self.access_key_id!r}, "
			f"secret_access_key=<redacted>, bucket={self.bucket!r}, "
			f"timeout={self.timeout!r}, attempts={self.attempts!r}, "
			f"region={self.region!r})"
		)
