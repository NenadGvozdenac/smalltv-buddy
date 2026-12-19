#!/usr/bin/env python3
"""python install.py [--dry-run | --uninstall]: see buddy/app/installer.py"""
import sys

from buddy.app.installer import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
