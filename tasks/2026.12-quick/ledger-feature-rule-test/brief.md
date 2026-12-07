## `ledger rule test`

When I'm writing rules I keep adding one, running `ledger categorise --all` and checking what
changed. I'd like to try a description against my rules without touching anything:

```
$ ledger rule test "POS COUNTDOWN METRO WELLINGTON 4821"
COUNTDOWN METRO WELLINGTON -> Groceries (rule 1: countdown)
```

- Takes a description the way the bank writes it, cleans it into a payee the same way an import
  does, and shows that payee.
- Shows the category and the id of the rule that would win (same priority order the real
  categorising uses).
- If nothing matches, print something with "no rule matches" in it and exit with status 1, so I can
  use it in a script.
- Doesn't change any data.
