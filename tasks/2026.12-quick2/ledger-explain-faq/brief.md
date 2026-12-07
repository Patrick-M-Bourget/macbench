Hi! I'm writing the FAQ for the help site and I keep getting these wrong from memory. Could you work
out what Ledger *actually* does in each case (check the code or try it, please don't guess) and put the
answers in `ANSWERS.json` at the top of the repo? One JSON object with exactly these keys. Amounts in
whole cents as integers (negative = money out), counts as integers, names as strings. No code changes
needed. -- Sam

1. `payee_eftpos`: the payee Ledger stores for the bank description `EFTPOS POS Z ENERGY 2GO 041`.
2. `payee_visa`: the payee for `VISA PURCHASE #4471 NEW WORLD 0293 THORNDON`.
3. `amount_cents`: the amount stored for a Northbank row whose Amount cell is `(1,204.50-)`.
4. Someone imports these two Northbank files into the same account, A first, then B.

   A:
   ```
   Date,Description,Amount
   02/11/2026,COFFEE SUPREME,-5.50
   02/11/2026,COFFEE SUPREME,-5.50
   03/11/2026,BAKERY,-4.00
   ```
   B:
   ```
   Date,Description,Amount
   02/11/2026,COFFEE SUPREME,-5.50
   02/11/2026,COFFEE SUPREME,-5.50
   02/11/2026,COFFEE SUPREME,-5.50
   03/11/2026,BAKERY,-4.00
   04/11/2026,BAKERY,-4.00
   ```
   `coffee_count`: how many COFFEE SUPREME transactions the account has afterwards.
   `second_import_added` and `second_import_skipped`: what importing B reports as added and skipped.
5. The only rules are, added in this order: `ledger rule add uber Transport`, then
   `ledger rule add "UBER *EATS" "Eating out" --priority 5`.
   `rule_uber_eats_auckland`: the category given to a transaction whose payee is `UBER EATS AUCKLAND`.
   `rule_uber_eats`: the category for payee `UBER EATS`.
6. `trend_months_60` and `trend_months_0`: how many months `ledger trend --months 60` and
   `ledger trend --months 0` show.
7. In November there's a salary of $1,000.00 (no category), a $100.00 Groceries shop, and a $20.00
   refund also categorised Groceries. For the November report:
   `report_money_in_cents`, `report_money_out_cents`, and `report_groceries_spent_cents` (what the
   Groceries line shows as spent).
8. `schema_version`: the `PRAGMA user_version` of a brand-new database created by this version.
9. Food has a $400 budget for November and Groceries has $300. After `ledger category rename Food Groceries`,
   `merged_budget_cents`: Groceries' November budget.
