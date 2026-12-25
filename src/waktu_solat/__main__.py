"""Allow launching via `python3 -m waktu_solat`."""

from .application import main

if __name__ == "__main__":
    raise SystemExit(main())
