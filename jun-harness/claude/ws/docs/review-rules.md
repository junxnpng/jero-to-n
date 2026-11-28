# Review rules

- Reviews are started by the delivery script, never by the author. Plan and design: GPT
  (Astra, medium); impl: GPT (Sol, high); high risk adds a Claude (fable) review. When GPT
  cannot review at all: normal risk gets a Claude review marked `cross: false`, and the
  delivery script records `review-substitute` (from gpt, to claude) for that request; high
  risk is escalated.
- The reviewer reads only its input copy (`in/`) and writes only `out/review.md`, whose first
  three lines are:
  ```
  verdict: pass|fix
  open_high: <n>
  target: <doc fingerprint or head SHA>
  ```
- A result counts only for the request (`req`) and the target it names. A changed document,
  a new commit or a moved base makes it stale; the review runs again. `open_high` is an
  integer >= 0, and a pass needs 0.
- More than two fix rounds on one task are escalated. A request with `--rejected-high N > 0`
  goes to a judge.
