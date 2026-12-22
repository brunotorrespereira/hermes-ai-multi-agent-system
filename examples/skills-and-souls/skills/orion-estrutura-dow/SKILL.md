---
name: orion-estrutura-dow
description: Dow theory and market structure (highs/lows, BOS, CHoCH), trend vs. range on WIN/WDO chart screenshots.
version: 1.0.0
metadata: {hermes: {tags: [trading, technical-analysis, orion]}}
---
<!--
  Origin: HERMES skill `orion-estrutura-dow`. Sanitized example.
  [ADAPTED] translated from Brazilian Portuguese; tags translated. Structure and rules faithful.
-->
# Market structure and Dow theory

## When to use
Whenever at least 4 highs/lows are legible. It is the basis for every other reading.

## Procedure
1. Mark the visible **pivots** (high = a high with lower highs on both sides; low = the inverse).
   Note price and time.
2. Classify the sequence:
   - **Uptrend**: higher highs and higher lows (HH + HL). **Downtrend**: LH + LL.
   - **Range**: no progression; record the upper and lower bounds.
3. **Break of structure (BOS)**: a close beyond the last pivot **in** the trend direction → continuation.
4. **Change of character (CHoCH)**: a close beyond the last pivot **against** the trend → first
   reversal signal; reversal is confirmed only by a new pivot in the opposite direction
   (Dow: a trend holds until a clear reversal signal).
5. Dow hierarchy: **primary** trend (highest visible timeframe), **secondary** (corrections),
   **minor** (noise).
6. Volume confirmation (if visible): impulses with more volume than corrections reinforce the trend.

## Pitfalls
- A wick beyond the pivot without a close beyond it is **not** a BOS (possible stop hunt; see
  `orion-rompimentos-pullbacks`).
- In a range, do not declare a trend; use the bounds as levels.
- Do not invent pivots outside the visible area of the screenshot.

## Expected output (for the plan)
`Structure`: trend (up/down/range) per timeframe, last BOS/CHoCH with price, key pivots with price.
