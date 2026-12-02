from collections.abc import Generator
from contextlib import contextmanager
from datetime import timedelta
import os
import socket
from threading import Thread
from unittest.mock import patch

import boto3
from luna.test.assertion import assert_eq, assert_not_in, assert_raises
from moto import mock_aws

from helios.storage import DriverError, KeyNotFoundError
from helios.storage.driver import s3
from helios.url import URL

ENDPOINT = URL.parse("https://s3.us-east-1.amazonaws.com")


@contextmanager
def service() -> Generator[None]:
	with mock_aws():
		client = boto3.client("s3", region_name="us-east-1")
		client.create_bucket(Bucket="attachments")
		yield


def test_gets_stored_content():
	with service():
		driver = s3.Driver(
			ENDPOINT,
			"reader-key-id",
			"reader-secret",
			"attachments",
			timedelta(seconds=10),
			1,
		)

		driver.put("posts/intro", b"Hello")

		assert_eq(driver.get("posts/intro"), b"Hello")


def test_put_replaces_existing_content():
	with service():
		driver = s3.Driver(
			ENDPOINT,
			"reader-key-id",
			"reader-secret",
			"attachments",
			timedelta(seconds=10),
			1,
		)
		driver.put("posts/intro", b"Hello")

		driver.put("posts/intro", b"Goodbye")

		assert_eq(driver.get("posts/intro"), b"Goodbye")


def test_get_raises_for_a_missing_key():
	with service():
		driver = s3.Driver(
			ENDPOINT,
			"reader-key-id",
			"reader-secret",
			"attachments",
			timedelta(seconds=10),
			1,
		)

		with assert_raises(KeyNotFoundError):
			driver.get("posts/intro")


def test_get_raises_for_a_deleted_key():
	with service():
		driver = s3.Driver(
			ENDPOINT,
			"reader-key-id",
			"reader-secret",
			"attachments",
			timedelta(seconds=10),
			1,
		)
		driver.put("posts/intro", b"Hello")

		driver.delete("posts/intro")

		with assert_raises(KeyNotFoundError):
			driver.get("posts/intro")


def test_deleting_a_missing_key_succeeds():
	with service():
		driver = s3.Driver(
			ENDPOINT,
			"reader-key-id",
			"reader-secret",
			"attachments",
			timedelta(seconds=10),
			1,
		)

		driver.delete("posts/intro")

		assert_eq(driver.keys(""), [])


def test_keys_sorts_complete_keys():
	with service():
		driver = s3.Driver(
			ENDPOINT,
			"reader-key-id",
			"reader-secret",
			"attachments",
			timedelta(seconds=10),
			1,
		)
		driver.put("posts0", b"Hello")
		driver.put("posts/intro", b"Hello")
		driver.put("posts-old", b"Hello")

		assert_eq(driver.keys(""), ["posts-old", "posts/intro", "posts0"])


def test_keys_matches_a_string_prefix():
	with service():
		driver = s3.Driver(
			ENDPOINT,
			"reader-key-id",
			"reader-secret",
			"attachments",
			timedelta(seconds=10),
			1,
		)
		driver.put("posts/draft", b"Hello")
		driver.put("posts/intro", b"Hello")
		driver.put("postscript", b"Hello")
		driver.put("tags/python", b"Hello")

		assert_eq(driver.keys("post"), ["posts/draft", "posts/intro", "postscript"])
		assert_eq(driver.keys("posts/i"), ["posts/intro"])


def test_put_raises_for_a_missing_bucket():
	with service():
		driver = s3.Driver(
			ENDPOINT,
			"reader-key-id",
			"reader-secret",
			"exports",
			timedelta(seconds=10),
			1,
		)

		with assert_raises(DriverError):
			driver.put("posts/intro", b"Hello")


def test_get_raises_for_a_missing_bucket():
	with service():
		driver = s3.Driver(
			ENDPOINT,
			"reader-key-id",
			"reader-secret",
			"exports",
			timedelta(seconds=10),
			1,
		)

		with assert_raises(DriverError):
			driver.get("posts/intro")


def test_delete_raises_for_a_missing_bucket():
	with service():
		driver = s3.Driver(
			ENDPOINT,
			"reader-key-id",
			"reader-secret",
			"exports",
			timedelta(seconds=10),
			1,
		)

		with assert_raises(DriverError):
			driver.delete("posts/intro")


def test_keys_raises_for_a_missing_bucket():
	with service():
		driver = s3.Driver(
			ENDPOINT,
			"reader-key-id",
			"reader-secret",
			"exports",
			timedelta(seconds=10),
			1,
		)

		with assert_raises(DriverError):
			driver.keys("")


def test_keys_returns_every_page():
	with service(), patch.dict(os.environ, {"MOTO_S3_DEFAULT_MAX_KEYS": "2"}):
		driver = s3.Driver(
			ENDPOINT,
			"reader-key-id",
			"reader-secret",
			"attachments",
			timedelta(seconds=10),
			1,
		)
		driver.put("posts/a", b"Hello")
		driver.put("posts/b", b"Hello")
		driver.put("posts/c", b"Hello")
		driver.put("posts/d", b"Hello")
		driver.put("posts/e", b"Hello")

		assert_eq(
			driver.keys(""),
			["posts/a", "posts/b", "posts/c", "posts/d", "posts/e"],
		)


def test_get_raises_for_an_interrupted_download():
	with socket.create_server(("127.0.0.1", 0)) as listener:
		server = Thread(target=send_truncated_response, args=[listener])
		server.start()
		try:
			port = listener.getsockname()[1]
			driver = s3.Driver(
				URL.parse(f"http://127.0.0.1:{port}"),
				"reader-key-id",
				"reader-secret",
				"attachments",
				timedelta(seconds=1),
				1,
			)

			with assert_raises(DriverError):
				driver.get("posts/intro")
		finally:
			server.join()


def test_raises_for_a_relative_endpoint():
	with assert_raises(ValueError):
		s3.Driver(
			URL("/attachments"),
			"reader-key-id",
			"reader-secret",
			"attachments",
			timedelta(seconds=10),
			1,
		)


def test_config_repr_leaves_out_the_secret():
	config = s3.Config(
		ENDPOINT,
		"reader-key-id",
		"reader-secret",
		"attachments",
		timedelta(seconds=10),
		1,
	)

	assert_not_in("reader-secret", repr(config))


def send_truncated_response(listener: socket.socket):
	connection, _ = listener.accept()
	with connection:
		request = b""
		while b"\r\n\r\n" not in request:
			chunk = connection.recv(4096)
			if not chunk:
				break
			request += chunk
		# The declared length is longer than the content, so closing the
		# connection interrupts the download.
		connection.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\nHello")
