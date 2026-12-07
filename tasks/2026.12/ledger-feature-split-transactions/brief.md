# Split a transaction across categories

Lots of people do one big supermarket run that's partly food and partly household stuff, or
one Amazon order that's a gift plus something for the house. Right now a transaction can only
have one category, so their budgets are off every month. Let's let people split a transaction.

## What we want

**CLI**

```
ledger tx split 42 Groceries=80 Household=32.65
ledger tx split 42 --clear
```

The first splits transaction 42 into two parts; the second undoes the split (the transaction goes
back to uncategorised). `ledger tx show 42` should list the parts with their amounts.

**API**

- `PUT /transactions/{id}/splits` with
  `{"splits": [{"category": "Groceries", "amount": "80.00"}, {"category": "Household", "amount": "32.65"}]}`
  splits it and returns the transaction.
- `DELETE /transactions/{id}/splits` undoes it and returns the transaction.
- Every transaction the API returns gets a `splits` list: `[]` when it isn't split, otherwise the
  parts as `{"category": ..., "amount": ...}` in the order they were given.

## Rules

- Part amounts are written as positive numbers, like on the receipt, whether it's a purchase or a
  refund. In the API they come back the same way (`"80.00"`).
- At least two parts, each with a category and an amount above zero, and they must add up to
  the transaction exactly, to the cent. Anything else is an error (exit code 1 on the CLI,
  HTTP 400 in the API) and leaves the transaction as it was. An unknown transaction id is a 404.
- Splitting again replaces the old split. Giving a split transaction a single category
  (`ledger tx categorise`, or `PATCH /transactions/{id}`) replaces the split.
- A split transaction's own `category` is empty (`null` in the API), but it isn't
  "uncategorised": it shouldn't turn up in `ledger tx list --uncategorised` /
  `GET /transactions?uncategorised=true`, or in the report's uncategorised total.

## Everywhere else

- The monthly report (CLI and `/reports/monthly`) and `ledger trend` count each part in its own
  category, so budgets reflect the split. Top payees still count the whole transaction once.
- Rules must never overwrite a split, including `ledger categorise --all` and
  `POST /rules/apply?overwrite=true`.
- Renaming a category (`ledger category rename`) renames it inside splits too.
