## High scores: show which runs were wins

On the menu's high-score tables you can't tell a Brickfall run where someone cleared every level
from one where they ran out of lives on level 4 with a similar score. Clearing the game should
count for something, so let's mark the wins.

- A run that ended in a win (the game's status was `won` when it finished: Brickfall's last level
  cleared, Coil's board filled) shows a ★ after its score in the table, like `2310 ★`.
- Runs that were lost show just the number, exactly as now.
- Everybody already has scores saved from before this change, and we don't know how those runs
  ended. Keep showing them, without a star.
- The order of the table doesn't change: highest score first, the older run first on a tie.

That's for every game, through the normal way finished runs get saved.
