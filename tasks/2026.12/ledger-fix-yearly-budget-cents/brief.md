Forwarding this from the support inbox. Can you take a look? -- Sam

---

> Hi,
>
> I've started using yearly budgets for the things I pay once or twice a year. I ran
>
>     ledger budget set-yearly Gifts 1000 --year 2027
>     ledger budget set-yearly Holidays 500 --year 2027
>
> and then `ledger budget list --year 2027` shows Gifts as **$999.96** and Holidays as
> **$500.04**. So one loses money and the other one makes some up! It's only a few cents but
> this is literally a money app, and I reconcile against my spreadsheet at the end of the year.
>
> What I'd expect: the twelve months add up to exactly what I typed in, and the months are as
> even as possible (no more than a cent apart). When it doesn't divide evenly, put the extra
> cents in the earliest months, so for the $1,000 it'd be January to April at $83.34 and May
> to December at $83.33. My Gifts budget for any month in the monthly report should match that.
>
> I set some of these up through the API (`PUT /budgets/{category}/year/{year}`) as well, same
> thing there.
>
> Thanks, Priya
