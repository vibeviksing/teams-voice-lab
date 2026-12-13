# Architecture and failover design

This describes the target design the lab models. It is a study of the pattern, not a record of a production deployment.

## Components

- **Teams Phone with Direct Routing.** Teams users place and receive PSTN calls through SBCs that the organisation operates, instead of buying calling plans from Microsoft.
- **Session Border Controllers.** Sit at the edge between Microsoft's voice infrastructure and the carrier. They terminate SIP over TLS, enforce security policy, translate between the two sides, handle media and report quality.
- **Carrier trunks.** SIP trunks to one or more carriers for PSTN reach.
- **Monitoring.** In production this role is filled by tools such as AudioCodes OVOC and the Teams Call Quality Dashboard. Here it is simulated.

## Resilience

| Failure | Design response |
|---|---|
| One SBC down | Voice routes list two SBCs. Teams tries the other when the first does not answer SIP OPTIONS or fails the call setup |
| Carrier trunk down | SBC routing rules fall back to a secondary trunk |
| Bad config pushed | Config lives in Git, is validated in CI before merge, and is applied with `-WhatIf` first. Rollback is reverting the commit and re-applying |
| Quality degrades without failing | Thresholds on loss, jitter, failed-call rate and MOS raise an incident in the dashboard and summary |

## Security considerations

- SIP signalling over TLS only, certificates from a public CA, expiry monitored.
- SBC accepts signalling only from Microsoft's published address ranges and from known carrier addresses.
- Rate limiting and call-count caps on every trunk to limit toll-fraud exposure.
- No credentials in the repository. API keys live in GitHub Secrets and are only used at build time.
- Least-privilege admin roles for whoever runs the apply script.

## Delivery flow

1. Edit `powershell/config/voice-routing.json` on a branch.
2. Pull request triggers CI: lint, schema and reference validation.
3. Merge to `main`.
4. Apply with `Set-TeamsVoiceRouting.ps1 -WhatIf`, review, then apply for real.
5. Watch the dashboard for regressions.

## What this lab does not cover

Scale, carrier interoperability quirks, emergency calling, number porting, compliance recording, change-board processes and the many corner cases of real SBC firmware. Those are learned on real systems.
