Shopping list page is blank for me this week. I added my aunt's mac and cheese recipe (it's American,
so "8 oz milk", "8 oz cheddar") and planned it for Thursday, next to the Classic Pancakes on Saturday.
The planner's fine, but the Shopping list page is just the header and nothing else, and the console
says:

```
Uncaught Error: Cannot convert oz to cup
    at convert (units.ts:73:11)
    at shopping.ts:43:51
    at Array.reduce (<anonymous>)
    at total (shopping.ts:43:28)
    at shopping.ts:74:8
    at Array.map (<anonymous>)
    at buildShoppingList (shopping.ts:71:63)
    at ShoppingListPage.tsx:30:30
    at mountMemo (react-dom_client.js?v=3c1f0a2e:6087:25)
    at Object.useMemo (react-dom_client.js?v=3c1f0a2e:20654:24)

The above error occurred in the <ShoppingListPage> component.
```

Last week (no mac and cheese) it was fine, and if I take the pancakes off it works again, with
the milk as "8 oz". With both it should just add the milk up, like it does for everything else.

-- Jo
