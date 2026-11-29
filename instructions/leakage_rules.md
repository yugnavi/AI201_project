# Leakage rules (non-negotiable)

1. **SPI reference:** fitted only on the 30 years before each event window (`spi.reference_for`). Never on the full series.
2. **Origins:** inputs end at origin month t; targets are t+1..t+3.
3. **ONI lag:** ONI for month m uses SST from m+1, so at origin t use ONI up to t-1 only.
4. **ML models** are refitted per fold on data before the window; no tuning on test windows. TSFM settings fixed before any test score.
5. **Live forecast:** freeze code + data hash, then forecast. Never edit after observing outcomes.

Any change that breaks these is refused, with the reason stated.
