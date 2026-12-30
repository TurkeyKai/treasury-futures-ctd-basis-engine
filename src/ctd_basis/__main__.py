"""Allow running as `python -m ctd_basis`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
