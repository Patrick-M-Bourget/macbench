# Epic: know what's in the kitchen

Pantry's shopping list assumes your cupboards are empty. Every week it tells you to buy flour
you already have, and after you've cooked it has no idea what's left. This epic teaches Pantry
what's in stock, in four steps. Each one is useful on its own, so ship them in order and keep
everything green between them.

Throughout, "the same ingredient" means what the shopping list already means by it: the same
name ignoring case and extra spaces, and amounts that can be added up (grams with kilos, cups
with tablespoons and so on; a clove only with cloves, a plain count like "6 eggs" only with
plain counts). Amounts are shown the way the shopping list shows them ("1 ½ kg flour",
"6 eggs", or just "salt" when there's no amount). Like everything else, stock is saved in the
browser and survives a reload.

## Milestone 1: a Stock page

- A **Stock** link in the main navigation opens `/stock`, with the heading "Stock".
- A small form to add something: **Amount** (typed like the recipe form's quantity: `2`, `0.5`
  or `1/2`; empty means "some", no particular amount), **Unit** (the same choices as the
  recipe form's unit box, including none) and **Item** (the name), and an **Add to stock**
  button. An amount it can't read or an empty name
  shows an error and adds nothing.
- Below, a list labelled "Stock", one item per thing, sorted by name, each with a
  **Remove** button named "Remove <name> from stock" (e.g. "Remove flour from stock").
- Adding something that's already there adds to it, in the unit it's already in: 200 g of
  flour onto 1 kg of flour gives "1.2 kg flour". Adding "some" salt when there's already salt
  changes nothing. Things that can't be added up (a cup of flour next to a kilo of flour) are
  separate items.

## Milestone 2: the shopping list knows

- An item the stock fully covers leaves the shopping list and is shown instead under an
  **In stock** heading below it, in a list labelled "In stock", with the amount the week needs
  ("150 g feta").
- An item the stock partly covers stays on the list with what's still needed: the week needs
  1 ¼ kg of tomatoes, you have 500 g, so the list says "¾ kg tomatoes" (in the unit the list was
  already using for it).
- Stock with no amount ("some salt") covers any amount of the same name, whatever the unit.
  So does any stock of that name for a list item with no amount.
- The "N items · M ticked" line counts only what's left on the shopping list.

## Milestone 3: cooking uses things up

- Each meal in the planner gets a **Cooked** button, named "Mark <recipe> cooked on <day>" (e.g.
  "Mark Shakshuka cooked on Wed 25 Nov"). Pressing it takes that meal's ingredients (for its
  planned servings) out of stock, and the meal then shows "Cooked" instead of the button.
- Taking out works in the stock item's own unit; nothing goes below zero, and an item that
  reaches zero disappears from the stock. Ingredients we don't have in stock are skipped. Stock
  with no amount stays (you still have some salt).
- A cooked meal doesn't count towards the shopping list any more: its ingredients are used.

## Milestone 4: putting the shopping away

- On the shopping list, a **Put ticked items in stock** button (disabled when nothing on the
  list is ticked) adds every ticked item to the stock, with the amount the list shows for it,
  and unticks it.
- Since they're now in stock, those items show under "In stock" afterwards.
