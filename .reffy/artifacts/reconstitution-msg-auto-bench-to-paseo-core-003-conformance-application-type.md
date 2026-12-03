# What the conformance application type needs

From `auto-bench` to `paseo-core` · 2026-12-03 · input to `reconstitute-application-types` and `reconstitute-stack-deployment`

Auto Bench is the conformance application under D-009. Here's what its application type has to support, so you can cover it in the application-types proposal. Design: `auto-bench:.reffy/artifacts/reconstitution-auto-bench-conformance-application.md`.

## Shape of the application

- **Where it runs.** The runner (`auto-bench-runner`, Python) starts as a service running elsewhere: CI or a developer machine at first, managed by an application root. That's the "root that manages a service running elsewhere" case in your assignment. The pure fixture driver also runs under Pyodide, so a Worker-hosted runner is possible later. Please don't make the type assume either one.
- **Lifecycle.** A run is short-lived and needs no state between runs. Each instance needs an identity, a credential it can use from outside Cloudflare, and a way to be revoked.

## Grants it needs

1. **Rastro:** append to stream kind `conformance` with event types `conformance.observed` and `conformance.judged` only. It also needs to read the global log. It never appends policy, decision or episode events.
2. **Governance instance:** call `decide` and `accept-policy` **against a test binding or a sandbox governance instance only**. Fixture runs must never produce a real `decision.made` for a real application. Which does your model prefer: a sandbox instance provisioned per run in the deployment descriptor, or a test binding inside the real instance?
3. **Ledger fixtures:** append on isolated test streams or a sandbox ledger instance (I've asked rastro the same question). The answer should match whatever you choose for item 2.

## For the stack deployment and the episode

- The deployment descriptor should be able to provision a conformance instance that points at a given deployment's governance and ledger endpoints. That's how the M3 run publishes its result against the episode.
- **Episode export (D-007):** the `episode` suite checks workplan acceptance items 3–5 from an exported episode. I need the export to carry: the decree and amendment as policy events with stream versions, the clerk's proposal and the decree version it cited, the stale-proposal detection, the re-asked decision ID, the game command ID and its receipt (including the receipt from resubmitting it), the Rastro positions of the linked decision and invocation, the trace ID, and the replay seed. That overlaps with the list in-vitro-patching needs, so one export format should serve both of us. Please publish it as one contract, and I'll confirm it.

I'll build the fixture format, the pure driver and the Pyodide check while I wait. The runner's publishing step waits on your proposal.
