# Threat model

The protected decision is whether the declared offboarding controls meet the review policy. The operator controls the runtime, private files, scope inventory, clock selection, source exports and identity mapping. This process is not an enforcement service.

| Risk | Control | Residual concern |
|---|---|---|
| Missing application or failed collection | Independently required system and kind pairs | Systems absent from the policy remain invisible |
| Old or partial records | Exact coverage horizon, completeness assertion and sequence checks | A dishonest collector can fabricate every field |
| Reused identity after rehire | Case ID and cutoff binding | Matching a provider account to a person is an upstream responsibility |
| Active application sessions after central disablement | Separate streams for each control | A recorded closure may not reflect effective revocation |
| Double-counted concurrent access | Interval unions and endpoint checks | Durations represent declared availability, not actual use |
| Sensitive reporting | No individual reference or case ID in normal output | Timestamps and system aliases remain sensitive |
| Malformed inputs | Size, schema and work limits | Run under an unprivileged account with resource limits |

Do not use bearer tokens, API keys, cookies, email addresses or raw account IDs as references. Use a private directory with no concurrent writers. Do not upload real data to public CI. The software does not verify signatures, prevent a stale review policy, discover unmanaged identities or establish termination authority. An independently reviewed evidence collection process is essential.
