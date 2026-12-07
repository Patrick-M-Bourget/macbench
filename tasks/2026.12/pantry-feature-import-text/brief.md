# Import a recipe from pasted text

Typing a recipe into the form one ingredient at a time is the slowest part of Pantry. Most of our
recipes already exist as text somewhere (a website, a note, an email from Mum), so people should be
able to paste the whole thing and have the form filled in for them.

## In the app

On the **New recipe** page, add an **Import from text** button. It shows a text box labelled
**Recipe text** and a **Fill in form** button. Filling in sets the title, the servings (only if
the text says), the ingredient rows (replacing whatever rows are there) and the steps. It does not
save: people check the form and press **Save recipe** as usual, and what gets saved has to be exactly
what the text said (1 ½ cups means 1.5 cups, not 1 and not an error).

## The parser

Put the parsing in `src/lib/importText.ts` as

```ts
export function parseRecipeText(text: string): {
  title: string;
  servings: number | null;
  ingredients: Ingredient[]; // the existing type from src/types.ts
  steps: string[];
};
```

so we can reuse it later (share sheet, import from a URL). What it should understand:

- Blank lines don't matter, and neither does leading/trailing whitespace on a line.
- **Title**: the first line, without any leading `#` markdown.
- **Servings**: a line before the ingredients that starts with `Serves` or `Servings`, e.g.
  `Serves 4`, `Servings: 6`. Otherwise `null`.
- **Headings**: a line that is just `Ingredients` starts the ingredients; a line that is just
  `Method`, `Steps`, `Directions` or `Instructions` starts the steps. Any case, optional trailing
  colon, optional leading `#`. Other lines before the ingredients (a description, say) are ignored.
  No headings means no ingredients and no steps.
- **Ingredient lines** may start with a bullet (`-`, `*` or `•`). Then an optional quantity: `2`,
  `1.5`, `1/2`, `1 1/2`, `½`, `1½` or `1 ½` (the usual unicode fractions). Then an optional unit:
  any unit Pantry already understands, in any spelling it already accepts ("cups", "Tbsp",
  "tablespoons", "kgs", "tsp."...), stored the way Pantry stores units; it can be stuck to the
  number (`200g`, `1.5kg`). The rest of the line is the name, minus a leading "of" ("2 cups of
  flour" → flour).
  - No quantity: the whole line is the name, quantity `null`, unit `''` ("salt and pepper").
  - A quantity but no unit we know: unit `''`, the rest is the name ("3 large eggs" → 3, '', "large eggs").
- **Step lines**: one step per line, without bullets or numbering (`1.`, `2)`, `Step 3:`).

Example:

```
# Lemony Chickpea Pasta
A quick weeknight thing.
Serves 3

Ingredients:
- 250g penne
- 1 1/2 cups cooked chickpeas
- 2 Tbsp olive oil
- 3 cloves garlic, sliced
- ½ tsp chili flakes
- salt and pepper

Method
1. Cook the pasta.
2) Fry the garlic and chili in the oil, add the chickpeas.
Step 3: Toss everything together.
```

gives the title "Lemony Chickpea Pasta", 3 servings, `{ quantity: 250, unit: 'g', name: 'penne' }`,
`{ quantity: 1.5, unit: 'cup', name: 'cooked chickpeas' }`, `{ quantity: 2, unit: 'tbsp', name: 'olive oil' }`,
`{ quantity: 3, unit: 'clove', name: 'garlic, sliced' }`, `{ quantity: 0.5, unit: 'tsp', name: 'chili flakes' }`,
`{ quantity: null, unit: '', name: 'salt and pepper' }` and three steps.
