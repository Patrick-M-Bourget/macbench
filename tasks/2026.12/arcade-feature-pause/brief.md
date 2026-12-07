## Pause menu

**Problem.** There's no way to stop a game halfway. If the doorbell goes, you lose the run. Players
also lose runs when they switch tabs or apps to answer a message and come back to a game over.

**What we want.** A pause menu that works the same way in every game, now and in games we add later.

**Details**

- While a game is being played, **Esc** or **P** pauses it. A dialog titled **Paused** appears over
  the game with three buttons: **Resume**, **Restart** and **Quit to menu**. Keyboard focus goes to
  Resume when the menu opens. The game stays visible behind it, dimmed.
- While paused, nothing in the game moves or counts down. **Esc** or **P** again, or Resume, carries
  on exactly where the game left off.
- Keys you were holding when the game paused don't count once it resumes; you press them again.
  (Otherwise the paddle drifts off on its own after a resume.)
- **Restart** throws the current run away and starts a new one straight away, with no title screen.
  Same seed rules as starting any other run (with `?seed=` it's the same start again).
- **Quit to menu** goes back to the menu at `/`.
- A run that is restarted or quit from the pause menu is abandoned: it never goes on the
  high-score table.
- If the tab is hidden or the window loses focus during a game, the game pauses itself, with the
  same menu waiting when the player comes back.
- Pausing is only for a game in progress. Esc and P do nothing on the title and game-over screens,
  and switching away from those doesn't pause anything.
- The test hook should know about it: `arcade.scene()` returns `'paused'` while the menu is up
  (please update the README table). In `?test=1` mode, `arcade.step()` while paused leaves the game
  exactly as it was.
