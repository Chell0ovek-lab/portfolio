# Flash Foundry · Courier Shift

![A route in Courier Shift](preview.png)

**[Open Flash Foundry, the public prototype studio](https://flash-foundry-arcade.peacefulhobby64.chatgpt.site)** · For the offline route game, download this repository and open [index.html](index.html).

What could you learn about a game before building a larger version? Flash Foundry pairs small playable prototypes with a way to let others try them. In the studio, two different mechanics can be configured and exported: fast visual matching, and planning a delivery route. The playtest flow lets players choose whether to leave feedback.

### One complete example

**Courier Shift** turns a map inspired by Belgrade into a small weighted graph. Pick up each order *before* reaching its destination, then compare your trip with the shortest possible route. The map is fictional; it is not a navigation tool.

1. Start with **Across the river** and choose a connected stop on each turn. Try to reach Dorćol with the order in 11 game minutes.
2. In **Double delivery** and **Rush hour**, collect and drop off several orders. The nearest stop is not necessarily the best next move.
3. The game offers hints and undo. Personal bests stay on this device.

The solver searches over both the current stop and the status of every order, so it can find a legal shortest route rather than just a path between two points. That same calculation supports the hints and the post-game comparison.

**Scope:** this folder contains a playable standalone export with an English interface (add `?lang=ru` for Russian). Playtest reports and hosted integrations are not included. The public studio is a separate project. Design and implementation were iterated with AI assistance.
