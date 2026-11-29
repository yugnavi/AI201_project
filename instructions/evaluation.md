# Evaluation

- Origins: every month in each event window (`config/experiment.yaml` `events`).
- Point forecast = median; quantiles 0.1–0.9.
- Metrics: MAE, CRPS; detection at SPI <= -1 (hit rate, false alarm rate, and Peirce/Hanssen-Kuipers skill if time).
- Headline table: skill relative to climatology, by horizon × event × model, univariate vs +ONI.
- Report per region too; regional differences are the policy result.
- Report honestly when TSFMs (or everything) lose to climatology.

## Forecast file schema
All models, each in its own venv, write one parquet schema:
`region, origin, target_month, horizon, model, run, q0.1..q0.9`. Scoring runs once in the base env.

## Planned layout
```
src/folds.py          # TODO: origins + leakage asserts
src/baselines_ml.py   # TODO: climatology, persistence, LightGBM, RF
src/run_tsfm.py       # TODO: --model chronos2|timesfm|timestral [--oni]
src/score.py          # TODO: MAE, CRPS, detection, skill vs climatology
src/live_forecast.py  # TODO: frozen live run + LIVE_MANIFEST.json
```
