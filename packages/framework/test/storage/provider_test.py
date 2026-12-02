from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import boto3
from luna.test.assertion import assert_eq
from moto import mock_aws

import helios.app
from helios.app import Config as AppConfig
from helios.routing import Router
import helios.storage
from helios.storage import Bucket
from helios.storage.driver import filesystem, s3
from helios.url import URL


class Attachments(Bucket):
	pass


class Exports(Bucket):
	pass


def test_provides_each_bucket_with_its_own_directory():
	with TemporaryDirectory() as directory:
		provider = helios.storage.Provider(
			{
				Attachments: filesystem.Config(Path(directory, "attachments")),
				Exports: filesystem.Config(Path(directory, "exports")),
			}
		)
		with helios.app.Application(AppConfig(), Router([]), [provider]) as app:
			app.container.get(Attachments).put("posts/intro", b"Hello")
			app.container.get(Exports).put("posts/intro", b"Goodbye")

		assert_eq(
			Path(directory, "attachments", "posts", "intro").read_bytes(), b"Hello"
		)
		assert_eq(Path(directory, "exports", "posts", "intro").read_bytes(), b"Goodbye")


def test_provides_a_bucket_in_the_configured_service():
	with mock_aws():
		client = boto3.client("s3", region_name="us-east-1")
		client.create_bucket(Bucket="attachments")
		provider = helios.storage.Provider(
			{
				Attachments: s3.Config(
					URL.parse("https://s3.us-east-1.amazonaws.com"),
					"reader-key-id",
					"reader-secret",
					"attachments",
					timedelta(seconds=10),
					1,
				),
			}
		)
		with helios.app.Application(AppConfig(), Router([]), [provider]) as app:
			app.container.get(Attachments).put("posts/intro", b"Hello")

		response = client.get_object(Bucket="attachments", Key="posts/intro")
		assert_eq(response["Body"].read(), b"Hello")
