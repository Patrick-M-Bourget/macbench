**Budget list shows Food twice**

I set my food budget at the start of the month:

    $ ledger budget set Food 400 -m 2026-11

and then put it up last week (typed it in lowercase this time):

    $ ledger budget set food 500 -m 2026-11

Now `ledger budget list -m 2026-11` has a "Food" line with $400.00 *and* a "food" line with $500.00,
and the total says $900.00. I only have one food budget!

Capitals don't matter anywhere else in Ledger (`ledger tx list -c food` finds all my Food
transactions, and the report lumps them together), so setting a budget for a category that already
has one should change that budget, however I type the name, not start a second one.
