#!/usr/bin/env python3
"""Command-line entry point for the Wanger Architect staging monitor."""

from wanger_architect.ops.synthetic_monitor import main


if __name__ == "__main__":
    raise SystemExit(main())
