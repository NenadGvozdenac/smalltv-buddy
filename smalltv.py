#!/usr/bin/env python3
"""SmallTV buddy. Run without arguments for help; the code is in buddy/ (this path is what the hooks call)."""
import sys

if __name__ == "__main__":
    if sys.argv[1:] == ["hook"]:
        try:
            from buddy.app.hook import run
            run()
        except Exception:
            pass                            # never get in Claude Code's way
    else:
        from buddy.app.cli import main
        sys.exit(main(sys.argv[1:]))
