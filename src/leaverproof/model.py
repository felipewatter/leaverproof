"""Strict JSON boundary. Validation errors never include supplied values."""

import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
SECOND = 1_000_000
LIMIT = 8 * 1024 * 1024
MAX_SECONDS = 31 * 86400
KINDS = ("account", "session", "token", "entitlement")
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
                   r"(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")
Lane = tuple[str, str]


class Invalid(ValueError):
    """Safe error for operator diagnostics."""


def check(ok, message):
    if not ok:
        raise Invalid(message)


def unique(pairs):
    obj = {}
    for key, value in pairs:
        check(key not in obj, "duplicate JSON key")
        obj[key] = value
    return obj


def reject_number(_):
    raise Invalid("integer required")


def decode(data):
    check(len(data) <= LIMIT, "input exceeds 8 MiB")
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                          parse_float=reject_number, parse_constant=reject_number)
    except Invalid:
        raise
    except (ValueError, RecursionError):
        raise Invalid("invalid UTF-8 JSON") from None


def load(path):
    try:
        file = Path(path)
        check(not file.is_symlink() and file.is_file(), "expected regular file")
        with file.open("rb") as stream:
            return decode(stream.read(LIMIT + 1))
    except Invalid:
        raise
    except (OSError, ValueError, OverflowError):
        raise Invalid("cannot read input") from None


def fields(obj, keys):
    check(type(obj) is dict and set(obj) == set(keys.split()), "missing or unexpected field")


def items(value, maximum, minimum=0):
    check(type(value) is list and minimum <= len(value) <= maximum, "invalid list size or type")
    return value


def integer(value, low=0, high=MAX_SECONDS):
    check(type(value) is int and low <= value <= high, "integer outside allowed range")
    return value


def ident(value):
    check(type(value) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", value),
          "invalid opaque identifier")
    return value


def instant(value):
    check(type(value) is str and STAMP.fullmatch(value) and not value.endswith("-00:00"),
          "explicit timestamp required")
    try:
        delta = datetime.fromisoformat(value) - EPOCH
        EPOCH + delta  # Reject conversion outside representable UTC bounds.
    except (ValueError, OverflowError):
        raise Invalid("invalid timestamp") from None
    return (delta.days * 86400 + delta.seconds) * SECOND + delta.microseconds


def utc(us):
    return (EPOCH + timedelta(microseconds=us)).isoformat().replace("+00:00", "Z")


def lane(row):
    system = ident(row["system"])
    check(re.fullmatch(r"[a-z][a-z0-9_-]{0,30}", system), "invalid system alias")
    check(row["kind"] in KINDS, "unsupported control")
    return system, row["kind"]


@dataclass(frozen=True)
class Policy:
    case: str
    cutoff: int
    as_of: int
    observe: int
    slas: dict[Lane, int]


@dataclass(frozen=True)
class Stream:
    through: int
    complete: bool
    initial: frozenset[str]
    events: tuple[tuple[int, str, str], ...]
    gap: bool


def policy(obj):
    fields(obj, "version case cutoff asOf observationSeconds controls")
    integer(obj["version"], 1, 1)
    cutoff, end = instant(obj["cutoff"]), instant(obj["asOf"])
    check(0 < end - cutoff <= MAX_SECONDS * SECOND, "invalid review horizon")
    observe = integer(obj["observationSeconds"], 1) * SECOND
    slas = {}
    for row in items(obj["controls"], 256, 1):
        fields(row, "system kind slaSeconds")
        key = lane(row)
        check(key not in slas, "duplicate control")
        slas[key] = integer(row["slaSeconds"]) * SECOND
    return Policy(ident(obj["case"]), cutoff, end, observe, slas)


def evidence(obj, p):
    fields(obj, "version case cutoff streams")
    integer(obj["version"], 1, 1)
    check(ident(obj["case"]) == p.case and instant(obj["cutoff"]) == p.cutoff,
          "case or cutoff mismatch")
    streams = {}
    total = 0
    for row in items(obj["streams"], 256):
        fields(row, "system kind through complete initial lastSeq events")
        key = lane(row)
        check(key in p.slas and key not in streams, "unknown or duplicate stream")
        through = instant(row["through"])
        check(p.cutoff <= through <= p.as_of, "invalid stream horizon")
        check(type(row["complete"]) is bool, "invalid completeness flag")
        initial = items(row["initial"], 10000)
        active = frozenset(ident(x) for x in initial)
        check(len(active) == len(initial), "repeated initial reference")
        last = integer(row["lastSeq"], 0, 50000)
        events = items(row["events"], 50000)
        total += len(initial) + len(events)
        check(total <= 50000, "evidence work limit exceeded")
        parsed = []
        previous, time = 0, p.cutoff
        gap = False
        for event in events:
            fields(event, "seq at action ref")
            seq = integer(event["seq"], 1, 50000)
            at = instant(event["at"])
            check(previous < seq <= last, "invalid event order")
            check(p.cutoff < at <= through and at >= time, "event time out of order or range")
            check(event["action"] in ("open", "close"), "unsupported action")
            gap |= seq != previous + 1
            parsed.append((at, event["action"], ident(event["ref"])))
            previous, time = seq, at
        streams[key] = Stream(through, row["complete"], active, tuple(parsed), gap or previous != last)
    return streams
