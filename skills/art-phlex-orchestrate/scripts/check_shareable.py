#!/usr/bin/env python3
"""Check that files are safe to share: no absolute paths, user names, emails or hosts.

Usage: check_shareable.py FILE [FILE ...]

Prints one line per finding (file:line: kind: text) and exits 1 if there is any.
Paths under /cvmfs/ are allowed: they are public and the same on every machine.
Standard library only (Python 3.8+).
"""

import getpass
import os
import re
import socket
import sys

ALLOWED_PREFIXES = ("/cvmfs/",)

# An absolute POSIX path: a slash at the start or after a space, quote, bracket, '=' or ':'
# (but not "://", which is a URL), followed by a path character.
POSIX_PATH = re.compile(r"(?:^|(?<=[\s`'\"(\[=]))(/[A-Za-z0-9_.-][^\s`'\")\]]*)")
WINDOWS_PATH = re.compile(r"\b[A-Za-z]:\\[^\s`'\"]+")
HOME_PATH = re.compile(r"(?:^|(?<=[\s`'\"(\[=]))~[A-Za-z0-9_.-]*/")
FILE_URL = re.compile(r"file://\S+")
EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
# Trailers and footers that name a tool are fine; an email in them is not.
TOKEN = re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]+)")


def personal_words():
    words = set()
    for value in (os.environ.get("USER"), os.environ.get("LOGNAME")):
        if value:
            words.add(value)
    try:
        words.add(getpass.getuser())
    except Exception:
        pass
    try:
        host = socket.gethostname()
        if host and host != "localhost":
            words.add(host)
            words.add(host.split(".")[0])
    except Exception:
        pass
    home = os.path.expanduser("~")
    if home and home != "/":
        words.add(home)
    return {w for w in words if len(w) >= 3}


def check_line(line, words):
    found = []
    for match in POSIX_PATH.finditer(line):
        path = match.group(1)
        if path.startswith(ALLOWED_PREFIXES) or path == "/":
            continue
        # "/" inside things like "and/or" never starts after whitespace, so this is a path.
        found.append(("absolute path", path))
    for pattern, kind in ((WINDOWS_PATH, "absolute path"), (HOME_PATH, "home path"),
                          (FILE_URL, "file URL"), (EMAIL, "email address"),
                          (TOKEN, "token")):
        for match in pattern.finditer(line):
            found.append((kind, match.group(0)))
    for word in words:
        if re.search(r"(?<![A-Za-z0-9_])" + re.escape(word) + r"(?![A-Za-z0-9_])", line):
            found.append(("user, host or home name", word))
    return found


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if len(argv) >= 2 else 2
    words = personal_words()
    total = 0
    for name in argv[1:]:
        try:
            with open(name, encoding="utf-8", errors="replace") as handle:
                lines = handle.readlines()
        except OSError as err:
            print(f"{name}: cannot read: {err}", file=sys.stderr)
            return 2
        for number, line in enumerate(lines, 1):
            for kind, text in check_line(line, words):
                total += 1
                print(f"{name}:{number}: {kind}: {text}")
    if total:
        print(f"{total} finding(s). Replace them with <worktree>/, <notes>/, $KIT/ or a "
              "path relative to the repository.", file=sys.stderr)
        return 1
    print("shareable: no absolute paths, user names, hosts, emails or tokens found")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
