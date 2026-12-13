# Decision log

Short records of why things are the way they are.

## 1. Static dashboard on GitHub Pages, data refreshed by Actions
**Context.** I want a public URL that stays up for free without running a server.
**Decision.** The dashboard is static HTML and JavaScript. A scheduled GitHub Actions workflow regenerates the JSON data and redeploys.
**Trade-off.** Data is only as fresh as the schedule, and the page cannot show real-time calls. Acceptable for a demo built on simulated data.

## 2. AI summary generated at build time
**Decision.** The summary is produced in the pipeline, with the API key in GitHub Secrets, and saved as JSON.
**Why.** A key in browser code would be public, and anyone could run up its cost. Build-time generation also makes the page fast and keeps it working if the API is unavailable.
**Fallback.** If there is no key or the call fails, a deterministic rule-based summary is used. The page labels which mode produced it.

## 3. Simulated data, clearly labelled
**Decision.** Metrics are generated, not real, and every surface says so.
**Why.** There is no production telephony environment to monitor, and presenting invented data as real would be misleading.

## 4. Open-source SIP server instead of an SBC product
**Decision.** The local lab uses Asterisk.
**Why.** Commercial SBCs need licences and hardware or cloud images. The goal is to learn SIP behaviour (registration, routing, media), which transfers. Vendor-specific configuration is studied from documentation.

## 5. Configuration as declarative JSON with a separate validator
**Decision.** Desired state lives in JSON. A validator runs in CI without needing a tenant. The apply script re-runs the validator before changing anything.
**Why.** Catches broken references and bad patterns early, makes reviews diff-friendly, and keeps the apply step idempotent.

## 6. Local-only lab, not a public SIP server
**Decision.** The lab binds to localhost.
**Why.** Internet-facing SIP servers are scanned and abused within minutes. The risk is not worth it for a portfolio piece. A recorded demo shows the same skills.
