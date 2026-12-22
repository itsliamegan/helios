import sys

from luna.cli import Program

from helios.console import New


class Helios(Program):
	name = "helios"
	commands = (New,)


def main():
	Helios.main(sys.argv)


if __name__ == "__main__":
	main()
