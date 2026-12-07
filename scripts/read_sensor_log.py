"""Print JSON lines from a sensor board SENSOR.BIN file."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from protocol.codec import FrameStream


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    stream = FrameStream()
    with args.log.open("rb") as source:
        while block := source.read(4096):
            for _, message in stream.feed(block):
                print(json.dumps(message))


if __name__ == "__main__":
    main()
