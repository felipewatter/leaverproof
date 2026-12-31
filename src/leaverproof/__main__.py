"""Command-line interface for LeaverProof."""

import argparse
import json
import sys

from . import __version__
from .engine import audit
from .model import Invalid, load

EXIT = {"PASS": 0, "BLOCK": 1, "INCOMPLETE": 3}


def describe(r):
    s = r["summary"]
    yield f"LeaverProof {__version__} | {r['decision']}"
    yield f"Verified controls: {s['verified']}/{s['required']} | open: {s['openControls']}"
    yield (f"Verified exposure: {s['exposureUs']/1e6:.13g}s | overdue: "
           f"{s['overdueUs']/1e6:.13g}s | peak: {s['peakControls']}")
    if r["codes"]:
        yield "Rules: " + ", ".join(r["codes"])
    for c in r["controls"]:
        prefix = f"{c['system']}/{c['kind']}"
        if c["coverage"] == "unknown":
            yield prefix + " UNKNOWN " + ", ".join(c["reasons"])
        else:
            yield (f"{prefix} open={c['openAtReview']} grants={c['newGrants']} "
                   f"overdue={c['overdueUs']/1e6:.13g}s " + " ".join(c["codes"])).rstrip()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Review offboarding evidence offline.",
                                     allow_abbrev=False)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("policy", help="trusted control inventory and review window")
    parser.add_argument("evidence", help="normalized lifecycle evidence")
    parser.add_argument("--json", action="store_true", help="emit deterministic JSON")
    args = parser.parse_args(argv)
    try:
        report = audit(load(args.policy), load(args.evidence))
    except Invalid as err:
        print(f"INVALID: {err}", file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True, separators=(",", ":"))
          if args.json else "\n".join(describe(report)))
    return EXIT[report["decision"]]


if __name__ == "__main__":
    sys.exit(main())
