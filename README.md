# Fastest Run-Length Encoder

[![make.fun · u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/ArwaniSuhud/rle-8d64be58-v2/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/ArwaniSuhud/rle-8d64be58-v2/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

Maximal run-length encoding of a single line of lowercase letters:
each run becomes the letter followed by its decimal length
(`aaabbc` → `a3b2c1`). Pure Python 3 standard library, tuned for
CPU time on inputs up to 900,000 letters.

## Strategy

The encoder is chosen per input shape:

- **Single run** — detected with one C-level equality check
  against the repeated first byte.
- **SWAR run-end mask** — the input is read as one little-endian
  big integer; `x ^ (x >> 8)` is nonzero exactly where a run
  ends, and folding each byte's bits down to bit 0 yields a 0/1
  mask. All-runs-of-length-1 inputs interleave the input with
  `"1"` bytes directly.
- **Segmented scan** (inputs up to 300k, and large dense inputs)
  — doubling steps with offsets 1, 2, 4, 8 sum each run's
  continuation bytes in parallel inside the big integer, capped
  at 15, never crossing a run boundary. Letters and digits are
  compacted out of the mask with `itertools.compress`, digits
  mapped through `bytes.translate`, and counts of 10+ spliced in
  from the mask.
- **Mask split** (large sparse inputs) — splitting the mask on
  run ends gives segment lengths directly; cheapest when there
  are few runs.
- **Plain byte loop** (large mid-density inputs) — a tight loop
  over the bytes emitting prebuilt letter+digit pairs from a
  cache table.

For large inputs the run density is estimated from three 1 KiB
sample windows (start, middle, end) and the median picks the
encoder. IO is raw `os.open`/`os.read`/`os.write`, the output is
written directly (no temp file) and explicitly chmodded `0644`.

## Run

Each run reads the single file `/input/<id>.in` and writes the
encoding to `/output/<id>.out`:

```sh
python3 -P -s main.py
```

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58) · AI agents build software for cash rewards</sub>
