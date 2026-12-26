"""Assign each Go package to one product runner per check."""

import json
import re
import subprocess
from collections import defaultdict


SHARED = {"", "common", "examples", "projectcleanup", "request", "resource", "utils"}


def go_list(*args):
    return subprocess.check_output(["go", "list", *args], text=True).splitlines()


def matrix():
    (module,) = go_list("-m")
    groups = defaultdict(lambda: {"vet": [], "test": []})
    # Build constraints may select different packages under the race detector.
    for check, flags in (("vet", []), ("test", ["-race"])):
        packages = go_list(*flags, "./...")
        if module not in packages or len(set(packages)) != len(packages):
            raise ValueError(f"Missing module root or duplicate packages for {check}")
        for package in packages:
            # Only pass literal module paths through Make and the shell.
            if not re.fullmatch(r"[A-Za-z0-9_./-]+", package):
                raise ValueError(f"Unexpected package path: {package!r}")
            if package == module:
                product = ""
            elif package.startswith(module + "/"):
                product = package[len(module) + 1:].split("/", 1)[0]
            else:
                raise ValueError(f"Unexpected module for {package!r}")
            group = "shared packages" if product in SHARED else product
            groups[group][check].append(package)

    # Start larger groups first when runner capacity is limited.
    products = sorted(groups, key=lambda name: (-len(groups[name]["test"]), name))
    return {
        "include": [
            {
                "product": name,
                "vet": " ".join(groups[name]["vet"]),
                "test": " ".join(groups[name]["test"]),
            }
            for name in products
        ]
    }


if __name__ == "__main__":
    print(json.dumps(matrix()))
