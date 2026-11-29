# Rules for AI assistants

- Follow `claims.md` and `leakage_rules.md` exactly; refuse changes that break leakage rules and say why.
- Never invent data, results, citations or model capabilities; mark unverified items "verify".
- Prefer the essential scope when time is short; ask before adding scope.
- Report honestly when TSFMs (or everything) lose to climatology.
- Code must run on a MacBook (CPU/MPS) or Colab CPU.
- Each TSFM runs in its own virtual env (`requirements/` has one file per env).

## Limitations to state
ERA5 tropical rainfall bias; 1–3 sample points per region; few independent Super El Niño events; SPI ignores temperature (SPEI later); PSA exposure is association, not causation; live forecast covers one event.
