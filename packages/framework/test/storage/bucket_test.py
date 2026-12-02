from pathlib import Path
from tempfile import TemporaryDirectory

from luna.test.assertion import assert_eq, assert_not, assert_raises

from helios.storage import Bucket, InvalidKeyError
from helios.storage.driver import filesystem


def test_stores_a_key_with_every_allowed_character():
	with TemporaryDirectory() as directory:
		bucket = Bucket(filesystem.Driver(Path(directory)))

		bucket.put("Posts/2026_intro-v2.md", b"Hello")

		assert_eq(bucket.get("Posts/2026_intro-v2.md"), b"Hello")


def test_put_refuses_a_key_outside_the_bucket():
	with TemporaryDirectory() as directory:
		bucket = Bucket(filesystem.Driver(Path(directory, "attachments")))

		with assert_raises(InvalidKeyError):
			bucket.put("../intro", b"Hello")

		assert_not(Path(directory, "intro").exists())


def test_get_refuses_a_key_outside_the_bucket():
	with TemporaryDirectory() as directory:
		bucket = Bucket(filesystem.Driver(Path(directory, "attachments")))
		Path(directory, "intro").write_bytes(b"Hello")

		with assert_raises(InvalidKeyError):
			bucket.get("../intro")


def test_delete_refuses_a_key_outside_the_bucket():
	with TemporaryDirectory() as directory:
		bucket = Bucket(filesystem.Driver(Path(directory, "attachments")))
		Path(directory, "intro").write_bytes(b"Hello")

		with assert_raises(InvalidKeyError):
			bucket.delete("../intro")

		assert_eq(Path(directory, "intro").read_bytes(), b"Hello")


def test_refuses_an_empty_key():
	with TemporaryDirectory() as directory:
		bucket = Bucket(filesystem.Driver(Path(directory)))

		with assert_raises(InvalidKeyError):
			bucket.put("", b"Hello")


def test_refuses_a_leading_slash():
	with TemporaryDirectory() as directory:
		bucket = Bucket(filesystem.Driver(Path(directory)))

		with assert_raises(InvalidKeyError):
			bucket.put("/posts/intro", b"Hello")


def test_refuses_an_empty_segment():
	with TemporaryDirectory() as directory:
		bucket = Bucket(filesystem.Driver(Path(directory)))

		with assert_raises(InvalidKeyError):
			bucket.put("posts//intro", b"Hello")


def test_refuses_a_trailing_slash():
	with TemporaryDirectory() as directory:
		bucket = Bucket(filesystem.Driver(Path(directory)))

		with assert_raises(InvalidKeyError):
			bucket.put("posts/intro/", b"Hello")


def test_refuses_a_segment_that_starts_with_a_dot():
	with TemporaryDirectory() as directory:
		bucket = Bucket(filesystem.Driver(Path(directory)))

		with assert_raises(InvalidKeyError):
			bucket.put("posts/.intro", b"Hello")


def test_refuses_a_space():
	with TemporaryDirectory() as directory:
		bucket = Bucket(filesystem.Driver(Path(directory)))

		with assert_raises(InvalidKeyError):
			bucket.put("posts/first post", b"Hello")


def test_refuses_a_trailing_newline():
	with TemporaryDirectory() as directory:
		bucket = Bucket(filesystem.Driver(Path(directory)))

		with assert_raises(InvalidKeyError):
			bucket.put("posts/intro\n", b"Hello")


def test_keys_returns_a_name_that_is_not_a_valid_key():
	with TemporaryDirectory() as directory:
		bucket = Bucket(filesystem.Driver(Path(directory)))
		Path(directory, "first post").write_bytes(b"Hello")

		assert_eq(bucket.keys(), ["first post"])
