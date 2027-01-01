#!/usr/bin/env python3
"""Start the prototype: python3 prototype/run.py [--port 4321] [--brain api|code|replay]"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
if sys.version_info < (3, 10):
    sys.exit("This needs Python 3.10 or newer.")
if os.name == "nt":
    sys.exit("The sandbox needs macOS or Linux. On Windows, run this inside WSL.")
from builder.server import serve  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument("--port", type=int, default=4321)
a.add_argument("--brain", choices=["api", "code", "replay"], help="where answers come from (default: your Claude sign-in if there is one, otherwise the saved run)")
a.add_argument("--phone", action="store_true", help="also open it to phones on the same Wi-Fi, protected by a key in the link")
o = a.parse_args()
if o.brain:
    os.environ["PIP_BRAIN"] = o.brain
serve(o.port, o.phone)
