The CLI got `--min` / `--max` on `ledger tx list` a while back but the API never did, and my little
dashboard needs it ("everything over $500 this month").

Please add `min` and `max` query parameters to `GET /transactions`:

- `GET /transactions?min=500&month=2026-11`, `GET /transactions?max=5.50`
- Same meaning as the CLI: they compare the size of the amount, ignoring the sign, and both ends
  are inclusive. Values are dollars, written the way the CLI accepts them (`500`, `5.50`).
- They combine with the existing filters.
- A value that isn't an amount is a 400 with a `detail`, like the other bad inputs.
