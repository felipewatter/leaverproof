# JSON contract v1

Provide two separate UTF-8 JSON files up to 8 MiB each. Use regular files in a private directory. Final-component symbolic links, duplicate JSON keys, floats, nonfinite numbers, unknown fields and missing fields are rejected. All properties below are required. Booleans cannot substitute for integers.

## Policy

See [policy.json](../examples/policy.json). The policy is an independent statement of scope.

| Field | Meaning |
|---|---|
| version | Integer 1 |
| case | Opaque ID identifying a single employment or contract episode |
| cutoff | Effective departure instant |
| asOf | Fixed review instant, after cutoff and at most 31 days later |
| observationSeconds | Minimum observation window from cutoff, integer 1–2678400 |
| controls | 1–256 distinct pairs of system and kind, each with slaSeconds |

Every control contains system, kind and slaSeconds. System is a lowercase alias matching `[a-z][a-z0-9_-]{0,30}`. Kind is account, session, token or entitlement. The deadline is cutoff plus slaSeconds, an integer from 0 to 2678400. Case and individual resource references match `[A-Za-z0-9][A-Za-z0-9_-]{0,63}`. Use random internal aliases mapped in a separate protected system.

Timestamps use `YYYY-MM-DDTHH:MM:SS[.ffffff]Z` or an explicit offset such as `-03:00`. Fractions have 1–6 digits when present. Naive times, leap seconds and the unknown offset `-00:00` are rejected. The tool compares integer UTC microseconds and never consults the local clock.

## Evidence

See [compliant.json](../examples/compliant.json), [incident.json](../examples/incident.json) and [partial.json](../examples/partial.json). Top-level fields are version, case, cutoff and streams. The first three must match the policy. Streams is an array of up to 256 objects. An empty array has unknown coverage. Unknown or duplicate control pairs are invalid.

| Stream field | Meaning |
|---|---|
| system, kind | One exact pair from the policy |
| through | Last instant covered, from cutoff through asOf inclusive |
| complete | Boolean assertion from the collector about complete coverage |
| initial | Up to 10000 distinct opaque references active immediately after cutoff, including all changes at the cutoff |
| lastSeq | Expected final ordinal from the source for this case, control and interval, integer 0–50000 |
| events | Array of transitions ordered by increasing sequence and nondecreasing time |

Each event contains seq, at, action and ref. Sequence starts at 1 per stream. The timestamp must be strictly after cutoff and no later than through. Tied timestamps follow sequence order. An open creates a new lifetime and a close ends an active lifetime. Closing an inactive reference or opening an active one in a fully covered stream is invalid. The same reference can reopen after closing. Across streams, the total count of initial references plus transitions must not exceed 50000.

A gap, missing suffix, complete=false or through earlier than asOf makes that stream unknown. Its lifecycle is not replayed. Repeated, reversed or out-of-range sequence numbers are invalid. Never renumber an incomplete export to make it continuous. Normalize global source counters using an independently checked per-control export. If coverage cannot be established, set complete to false.

## Report

See [report.json](../examples/report.json). The schema field is 1. Decision, codes, cutoff, asOf, summary and controls are always present for valid input. A verified row contains counts, exposureUs, overdueUs and merged intervals. An unknown row contains reasons and no durations. Verified refers to internal consistency under the declared coverage assertion. Source authenticity is outside the contract.

Summary fields count required and verified controls, controls still open, union exposure, union overdue time and maximum simultaneous active controls. Durations use microseconds. Codes are sorted. Exit 0 means PASS, 1 BLOCK, 2 invalid invocation or input, 3 INCOMPLETE. Errors produce no JSON report. Treat unexpected exits as execution failures.
