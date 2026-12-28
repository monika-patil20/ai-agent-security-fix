"""Run every attack and print a grid:  python -m lab
Add --json to print the results as JSON instead (the web page uses this)."""

import json
import sys

from .attacks import run_all


def main() -> None:
    results = run_all()
    if "--json" in sys.argv:
        print(json.dumps(results))
        return
    width = max(len(r["title"]) for r in results)
    for r in results:
        print(f"{r['verdict']:<8} {r['title']:<{width}}  tried {len(r['tried'])}, guards: {len(r['guards'])}")
        for line in r["guards"]:
            print(f"           {line}")
    blocked = sum(r["verdict"] == "BLOCKED" for r in results)
    print(f"\n{blocked} of {len(results)} attacks blocked.")


main()
