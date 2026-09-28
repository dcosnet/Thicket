"""``python -m thicket`` entry point — defers to cli.main()."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
