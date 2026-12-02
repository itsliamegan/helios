from pathlib import Path
from tempfile import TemporaryDirectory

from luna.test.assertion import assert_eq, assert_raises

from helios.storage import KeyNotFoundError
from helios.storage.driver import filesystem


def test_gets_stored_content():
	with TemporaryDirectory() as directory:
		driver = filesystem.Driver(Path(directory))

		driver.put("posts/intro", b"Hello")

		assert_eq(driver.get("posts/intro"), b"Hello")


def test_creates_a_missing_directory():
	with TemporaryDirectory() as directory:
		driver = filesystem.Driver(Path(directory, "attachments"))

		driver.put("posts/intro", b"Hello")

		assert_eq(driver.get("posts/intro"), b"Hello")


def test_put_replaces_existing_content():
	with TemporaryDirectory() as directory:
		driver = filesystem.Driver(Path(directory))
		driver.put("posts/intro", b"Hello")

		driver.put("posts/intro", b"Goodbye")

		assert_eq(driver.get("posts/intro"), b"Goodbye")


def test_get_raises_for_a_missing_key():
	with TemporaryDirectory() as directory:
		driver = filesystem.Driver(Path(directory))

		with assert_raises(KeyNotFoundError):
			driver.get("posts/intro")


def test_get_raises_for_a_deleted_key():
	with TemporaryDirectory() as directory:
		driver = filesystem.Driver(Path(directory))
		driver.put("posts/intro", b"Hello")

		driver.delete("posts/intro")

		with assert_raises(KeyNotFoundError):
			driver.get("posts/intro")


def test_deleting_a_missing_key_succeeds():
	with TemporaryDirectory() as directory:
		driver = filesystem.Driver(Path(directory))

		driver.delete("posts/intro")

		assert_eq(driver.keys(""), [])


def test_keys_sorts_complete_keys():
	with TemporaryDirectory() as directory:
		driver = filesystem.Driver(Path(directory))
		driver.put("posts0", b"Hello")
		driver.put("posts/intro", b"Hello")
		driver.put("posts-old", b"Hello")

		assert_eq(driver.keys(""), ["posts-old", "posts/intro", "posts0"])


def test_keys_matches_a_string_prefix():
	with TemporaryDirectory() as directory:
		driver = filesystem.Driver(Path(directory))
		driver.put("posts/draft", b"Hello")
		driver.put("posts/intro", b"Hello")
		driver.put("postscript", b"Hello")
		driver.put("tags/python", b"Hello")

		assert_eq(driver.keys("post"), ["posts/draft", "posts/intro", "postscript"])
		assert_eq(driver.keys("posts/i"), ["posts/intro"])


def test_keys_leaves_out_hidden_files():
	with TemporaryDirectory() as directory:
		driver = filesystem.Driver(Path(directory))
		driver.put("posts/intro", b"Hello")
		Path(directory, "posts", ".intro").write_bytes(b"Hello")

		assert_eq(driver.keys(""), ["posts/intro"])
