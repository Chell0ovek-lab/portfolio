# Last Light Patrol

![Last Light Patrol at dusk](preview.png)

A three-lane timing game about protecting Pip, a glowworm crossing a moonlit marsh. A moth's shadow telegraphs which lane it will dive into. Move into that lane and flash as it closes in. Eight successful interceptions win the patrol; three missed dives end it.

**Try it:** open [index.html](index.html) in a modern browser after downloading the repository. Select **Start patrol**. Use the arrow keys and Space, the on-screen controls, or swipe and tap the play area on a phone.

### Building the encounter

* The first attack leaves more time to read the cue. Later waves arrive sooner; the player must switch lanes as well as time the flash.
* A fixed simulation step separates timings from the display frame rate. The same simulation can be stepped deterministically for testing.
* Reeds, fireflies, the glowworm and moths are drawn directly on a Canvas. Short action cues are synthesized in the browser. There are no external art, audio, or font downloads.

**Scope:** single-player, local practice. Nicknames, scores and the marsh counter stay in the current browser. No account, login or shared backend is included. This is a personal AI-assisted gameplay prototype, not a commercial release.
