"""Enzonic Deploy's conventional Python server entrypoint."""

from enzonic_proxy import main


if __name__ == "__main__":
    raise SystemExit(main())
