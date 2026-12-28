"""Run every attack and print a grid:  python -m lab"""

from .attacks import run_all


def main() -> None:
    results = run_all()
    width = max(len(r["title"]) for r in results)
    for r in results:
        print(f"{r['verdict']:<8} {r['title']:<{width}}  tried {len(r['tried'])}, guards: {len(r['guards'])}")
        for line in r["guards"]:
            print(f"           {line}")
    blocked = sum(r["verdict"] == "BLOCKED" for r in results)
    print(f"\n{blocked} of {len(results)} attacks blocked.")


main()
