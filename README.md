# Teams voice lab

[![CI](https://github.com/vibeviksing/teams-voice-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/vibeviksing/teams-voice-lab/actions/workflows/ci.yml)
[![Dashboard](https://github.com/vibeviksing/teams-voice-lab/actions/workflows/pages.yml/badge.svg)](https://vibeviksing.github.io/teams-voice-lab/)

**Live dashboard (simulated data): https://vibeviksing.github.io/teams-voice-lab/**

A personal learning project on the engineering side of enterprise telephony: Microsoft Teams Phone with Direct Routing through Session Border Controllers (SBCs). I am a full-stack developer with an AI background, and I built this to learn the domain by automating and monitoring it, treating voice configuration as code.

> **Note.** This is a lab where the monitoring data is currently simulated. The SBC lab uses Asterisk, an open-source PBX, to study the SIP and RTP fundamentals that SBCs build on. The PowerShell has not been run against a real tenant _yet_. The status table below says exactly what has been verified.

## What is in here

| Area | What it does | Status |
|---|---|---|
| [`dashboard/`](dashboard) + [`scripts/`](scripts) | Generates simulated SBC trunk metrics (packet loss, jitter, failed calls, MOS), detects incidents, writes a plain-English summary (rule-based, optional AI), and publishes a static dashboard | Working, tested in CI, deployed to GitHub Pages |
| [`powershell/`](powershell) | Declarative Teams Direct Routing config (JSON), a validator, and an idempotent apply script with `-WhatIf` | Validator runs in CI. Apply script written, not yet run on a real tenant |
| [`lab/`](lab) | Local Asterisk SIP server used to study SIP signalling, registration, routing and media | Scaffold, not yet tested end to end |
| [`.github/workflows/`](.github/workflows) | CI (tests, PowerShell lint, config validation) and scheduled build and deploy of the dashboard | Working |
| [`docs/`](docs) | Architecture, failover design and decision log | Written |

## Architecture

```mermaid
flowchart LR
  subgraph Users
    T[Teams clients]
  end
  subgraph Microsoft365[Microsoft 365]
    TP[Teams Phone<br/>Direct Routing]
  end
  subgraph Edge[Voice edge]
    S1[SBC primary]
    S2[SBC secondary]
  end
  PSTN[(Carrier / PSTN)]

  T --> TP
  TP -- SIP/TLS --> S1
  TP -- SIP/TLS --> S2
  S1 --> PSTN
  S2 --> PSTN

  subgraph Repo[This repository]
    C[voice-routing.json<br/>desired state]
    P[GitHub Actions<br/>validate + deploy]
    M[Metrics + anomaly summary]
    D[Dashboard<br/>GitHub Pages]
  end
  C --> P
  P -. applies .-> TP
  S1 -. metrics .-> M
  S2 -. metrics .-> M
  M --> D
```

In this lab the dashed "metrics" arrows are simulated, and the "applies" arrow is covered by the PowerShell script plus validation in CI.

## How the pieces map to the real job

| Real-world task | What I built to practise it |
|---|---|
| Design resilient voice routing | Two-SBC design with failover, documented in [`docs/architecture.md`](docs/architecture.md) |
| Automate provisioning | Idempotent PowerShell driven by a JSON desired state |
| CI/CD for configuration | Validation and linting on every pull request |
| Monitor and analyse call quality | Metrics, thresholds, incident grouping, summary |
| Explain results to stakeholders | Plain-English summary and a dashboard anyone can read |
| Understand SIP and SBC behaviour | Local lab with signalling captures |

## Run it locally

```bash
python scripts/generate_metrics.py
python scripts/summarize.py
python -m http.server -d dashboard 8000   # open http://localhost:8000
pip install pytest && pytest -q tests
```

## Publish your own copy

1. Fork or copy this repo and replace `YOUR-USERNAME` with your github username in this README and in `dashboard/index.html`.
2. In **Settings > Pages**, set **Source** to **GitHub Actions**.
3. Push to `main`. The workflow publishes the dashboard and refreshes it every 6 hours.
4. Optional: add an `ANTHROPIC_API_KEY` repository secret for AI-written summaries. Without it the rule-based summary is used. The key is only used at build time and never reaches the browser.

## Next steps

- Run `Set-TeamsVoiceRouting.ps1 -WhatIf` against a Microsoft 365 developer or trial tenant and record the result.
- Make a test call through the local SIP lab and add a Wireshark capture to `docs/img/`.
- Replace simulated metrics with data from the Teams call records API (Microsoft Graph).
- Study AudioCodes Direct Routing configuration guides and mirror their SBC settings in the lab.

## Licence

MIT. See [`LICENSE`](LICENSE).
