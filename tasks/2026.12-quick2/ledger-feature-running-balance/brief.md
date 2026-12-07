### Running balance in `ledger tx list`

I reconcile against my paper statements once a month, and the statement shows the balance after
every line. Could `ledger tx list` do that too when I'm looking at one account?

- When I pass `--account`, add a **balance** column after the amount: the account's balance after that
  transaction. Ledger doesn't know what was in the account before my first import, so count from $0.00:
  it's everything in that account up to and including that row, in the order the list shows them.
- Filters (`--month`, `--category`, `--payee`, `--min`/`--max`...) only pick which rows are shown. The
  balance on a row is still the account's real balance at that point, so the November list carries on
  from where October finished, even though I usually import my older statements later.
- Without `--account` there's no balance column; a balance across several accounts doesn't mean much.
- The API should match: when `GET /transactions` is given an `account_id`, give each transaction a
  `balance`, written like `amount` (`"1234.50"`).
