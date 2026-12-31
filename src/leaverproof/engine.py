"""Replay normalized access lifecycles without retaining references in reports."""

from collections import Counter

from .model import check, evidence, policy, utc


def merged(spans):
    result = []
    for start, end in sorted(spans):
        if start >= end:
            continue
        if result and start <= result[-1][1]:
            result[-1] = result[-1][0], max(result[-1][1], end)
        else:
            result.append((start, end))
    return result


def duration(spans):
    return sum(end - start for start, end in spans)


def concurrency(spans, still_open):
    """Batch simultaneous starts and ends. Also count the right endpoint."""
    changes = Counter()
    for start, end in spans:
        changes[start] += 1
        changes[end] -= 1
    peak, active = still_open, 0
    for t in sorted(changes):
        active += changes[t]
        peak = max(peak, active)
    return peak


def replay(p, key, stream):
    # A reference may have several distinct lifetimes. Re-opening is always a finding.
    opened = dict.fromkeys(stream.initial, p.cutoff)
    lifetimes = []
    grants = 0
    for at, action, ref in stream.events:
        if action == "open":
            check(ref not in opened, "open on active reference")
            opened[ref] = at
            grants += 1
        else:
            check(ref in opened, "close on inactive reference")
            lifetimes.append((opened.pop(ref), at))
    lifetimes.extend((start, p.as_of) for start in opened.values())
    spans = merged(lifetimes)
    deadline = p.cutoff + p.slas[key]
    overdue = [(max(start, deadline), end) for start, end in spans if end > deadline]
    codes = []
    if opened:
        codes.append("LP02")
    if overdue:
        codes.append("LP03")
    if grants:
        codes.append("LP04")
    row = dict(system=key[0], kind=key[1], coverage="verified", codes=codes,
               initiallyOpen=len(stream.initial), openAtReview=len(opened), newGrants=grants,
               exposureUs=duration(spans), overdueUs=duration(overdue),
               intervals=[dict(start=utc(a), end=utc(b)) for a, b in spans])
    return row, spans, overdue


def audit(contract, snapshot):
    p = policy(contract)
    streams = evidence(snapshot, p)
    codes = set()
    if p.as_of - p.cutoff < p.observe:
        codes.add("LP05")
    controls, exposure, late = [], [], []
    open_controls = verified = 0
    for key in sorted(p.slas):
        stream = streams.get(key)
        issues = []
        if stream is None:
            issues.append("missing")
        else:
            if not stream.complete:
                issues.append("partial")
            if stream.through != p.as_of:
                issues.append("stale")
            if stream.gap:
                issues.append("sequence-gap")
        if issues:
            codes.add("LP01")
            controls.append(dict(system=key[0], kind=key[1], coverage="unknown",
                                 reasons=issues, codes=["LP01"]))
            continue
        row, spans, overdue = replay(p, key, stream)
        controls.append(row)
        verified += 1
        exposure.extend(spans)
        late.extend(overdue)
        open_controls += int(row["openAtReview"] > 0)
        codes.update(row["codes"])
    if codes.intersection({"LP02", "LP03", "LP04"}):
        decision = "BLOCK"
    elif codes:
        decision = "INCOMPLETE"
    else:
        decision = "PASS"
    summary = dict(required=len(p.slas), verified=verified, openControls=open_controls,
                   exposureUs=duration(merged(exposure)), overdueUs=duration(merged(late)),
                   peakControls=concurrency(exposure, open_controls))
    return dict(schema=1, decision=decision, codes=sorted(codes), cutoff=utc(p.cutoff),
                asOf=utc(p.as_of), summary=summary, controls=controls)
