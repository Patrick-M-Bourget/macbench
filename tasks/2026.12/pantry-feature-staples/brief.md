## Pantry staples

**Problem.** Every week the shopping list tells people to buy salt, olive oil and the like. Nobody
buys olive oil every week, so they have to read past the same items each time, and they've started
ignoring the list. This is the most common complaint in this month's feedback.

**What we want.** Let people mark an ingredient as a *staple*: something they always have in.
Staples are left off the shopping list, but stay visible in a separate spot so nobody wonders where
the salt went.

**Details**

- On the Shopping list page, every item gets a **Mark as staple** button.
- Marking an item takes it out of the main shopping list and shows it in a list of staples under a
  **Pantry staples** heading, below the main list. Each staple there has a **Not a staple** button
  that puts it back on the shopping list.
- A staple is an ingredient *name*, regardless of case or extra spaces, and regardless of unit or
  amount. If I mark salt, then "1 pinch salt" and plain "salt" both leave the list, in every week
  and for every recipe, including recipes added later.
- The summary line at the top ("12 items · 2 ticked") counts only what's left on the shopping list.
- Staples are remembered like everything else in Pantry, so they're still there after a reload.

Out of scope for now: a separate page for managing staples, and default staples for new users.
