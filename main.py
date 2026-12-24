#!/usr/bin/env python3
"""Waiting for Everyone Else.

A dachshund in a tilted paper crown and a gravy-stained napkin sits
upright at the head of a ruined Christmas dinner table, staring at
the camera as if it has merely been waiting politely for the other
guests. The picked-clean turkey, spilled gravy boat and cranberry
paw prints on the tablecloth tell the real story.

The entry program validates the bundled picture against the gate's
caps (a whole JPEG, at most 1 MiB and 1024x1024) and then writes it
to /output/entry.png, where the competition gate and judge read it.
"""

import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "dog.jpg")
DESTINATION = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
MAX_BYTES = 1024 * 1024
MAX_SIDE = 1024


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Return (width, height) from the JPEG start-of-frame marker."""
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        raise ValueError("picture is not a JPEG (missing SOI marker)")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("picture is not a whole JPEG (missing EOI marker)")
    offset = 2
    while offset + 4 <= len(data):
        if data[offset] != 0xFF:
            raise ValueError(f"corrupt JPEG segment at byte {offset}")
        marker = data[offset + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0 / SOF1 / SOF2
            height, width = struct.unpack_from(">HH", data, offset + 5)
            return width, height
        if marker == 0xDA:  # start of scan: no frame header found
            break
        segment_length = struct.unpack_from(">H", data, offset + 2)[0]
        offset += 2 + segment_length
    raise ValueError("no JPEG frame header found")


def load_validated_picture(path: str) -> bytes:
    with open(path, "rb") as handle:
        data = handle.read()
    if len(data) > MAX_BYTES:
        raise ValueError(f"picture is {len(data)} bytes, over the 1 MiB cap")
    width, height = jpeg_dimensions(data)
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(f"picture is {width}x{height}, over the 1024 cap")
    print(f"validated {path}: {width}x{height}, {len(data)} bytes")
    return data


def write_atomically(destination: str, data: bytes) -> None:
    directory = os.path.dirname(destination) or "."
    os.makedirs(directory, exist_ok=True)
    temporary = os.path.join(directory, ".entry.png.tmp")
    with open(temporary, "wb") as handle:
        handle.write(data)
    os.replace(temporary, destination)


def main() -> int:
    try:
        data = load_validated_picture(SOURCE)
    except (OSError, ValueError) as error:
        print(f"entry picture failed validation: {error}", file=sys.stderr)
        return 1
    write_atomically(DESTINATION, data)
    print(f"wrote {DESTINATION} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
