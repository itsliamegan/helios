from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path

from luna.test.assertion import assert_eq, assert_raises

from helios.console.program import Program


def test_fails_without_application():
	stderr = StringIO()

	with redirect_stderr(stderr), assert_raises(SystemExit) as raised:
		Program.main(["serve"])

	assert_eq(raised.exception.code, 1)
	assert_eq(stderr.getvalue(), f"helios: error: no application in {Path.cwd()}\n")
