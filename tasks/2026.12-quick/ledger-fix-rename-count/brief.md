Small one, but it made me think I'd lost data:

```
$ ledger category rename Food Groceries
Renamed Food to Groceries (1 transaction)
```

There are 14 Food transactions and all 14 did move (`ledger tx list -c Groceries` shows them). The
API says the same thing (`{"transactions": 1}`). Renaming Fuel, which has no budget, gives the right
count, so it seems to be categories that have budgets. The count should be how many transactions
changed category.
