# Print this week

Lots of people plan on the laptop on Sunday and then want the week on paper: one sheet on the
fridge with what's for dinner each day, and the shopping list to take to the shop. Right now they
screenshot the planner and the list, which looks awful. Let's give them a page made for printing.

**The page**

- New page at `/print`. Like the planner and the shopping list, it shows the current week, or the
  week given as `?week=YYYY-MM-DD` (any day in that week).
- The page heading (h1) names the week the same way the planner does: "Week of 23 Nov 2026".
- Then two `<section>`s, each with an `<h2>`:
  - **Meals**: all seven days, Monday to Sunday, labelled like the planner labels them
    ("Mon 23 Nov"), each with the recipes planned for that day and their servings. Days with
    nothing planned are still listed, so there's room to scribble.
  - **Shopping list**: the same items as the week's shopping list, grouped under an `<h3>` per
    aisle, using the aisles the app already has and in the same order, and only aisles that have
    something in them. Items show their amount and name like the shopping list page does
    ("150 g feta"). Things already ticked off on the shopping list are left out.
- A **Print** button that opens the browser's print dialog.
- The planner gets a **Print this week** link that opens this page for the week being shown.

**On paper**

When printed, there should be no app header or navigation and no buttons: just the week. It should
fit nicely on A4 / Letter for a normal week and look good enough to stick on a fridge. The on-screen
version can look like a preview of the sheet. Use your judgement on the design.
