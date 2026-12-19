"""Command line interface for checking one saved ISBN-10."""

import os
import stat
import sys


def main():
    args = sys.argv[1:]
    if len(args) == 1 and args[0] in ("-h", "--help"):
        print("usage: isbn-10-check <path>\nchecks one saved ISBN-10")
        return 0
    if len(args) != 1 or (args[0].startswith("-") and args[0] != "-"):
        print("usage", file=sys.stderr)
        return 2

    try:
        mode = os.lstat(args[0]).st_mode
    except OSError:
        print("error unreadable")
        return 1
    if stat.S_ISLNK(mode):
        print("error symlink")
        return 1
    try:
        fd = os.open(args[0], os.O_RDONLY)
    except OSError:
        print("error unreadable")
        return 1
    try:
        try:
            data = os.read(fd, 65)
        finally:
            try:
                os.close(fd)
            except OSError:
                pass
    except OSError:
        print("error unreadable")
        return 1

    if len(data) == 65:
        print("error too-large")
        return 1
    if data.endswith(b"\n"):
        data = data[:-1]
    if any(not (48 <= byte <= 57 or byte in (45, 32, 88)) for byte in data):
        print("error bad-char")
        return 1
    core = bytes(byte for byte in data if byte not in (45, 32))
    if len(core) != 10:
        print("error bad-length")
        return 1
    if any(not 48 <= byte <= 57 for byte in core[:9]):
        print("error bad-char")
        return 1
    total = sum((10 if byte == 88 else byte - 48) * (10 - index)
                for index, byte in enumerate(core))
    if total % 11:
        print("error bad-check")
        return 1
    print("isbn-10 " + core.decode("ascii"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
