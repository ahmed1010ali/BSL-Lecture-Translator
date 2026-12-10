"""Standalone isolated renderer, without a database connection."""

import argparse
import json

from .pipeline import render_avatar
from .storage import root


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--resolution", type=int, choices=(720, 1080), default=720)
    parser.add_argument("--fps", type=int, default=12)
    parser.add_argument("--solid", action="store_true")
    args = parser.parse_args()
    print(json.dumps(render_avatar(root(), args.resolution, args.fps, solid=args.solid), indent=2))


if __name__ == "__main__":
    main()
