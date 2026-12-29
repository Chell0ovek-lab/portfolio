# Dot Island

**A tiny control room for parallel work.** Each of the six agents starts in a pool. When the coordinator assigns a task, it brings a ladder, and the assigned agent walks to a desk. Select an agent to inspect its role, task and status, or read the same information in the keyboard-accessible crew list.

![Six-agent island with pool, workstations and the crew roster in demo mode](preview.png)

### Try it in 30 seconds

Download this folder and open **`web/index.html`** in a modern browser. The English demo plays a fictional 40-second shift. Drag to rotate the island; use + and − to zoom. No installation, account, network requests or API key is needed in file mode.

### What it demonstrates

- **A product decision:** animation makes parallel assignments easy to scan; text provides the details. Movement is driven by transitions in the underlying status, not by a random activity timer.
- **An honest boundary:** the demo has its own scenario and is always labelled. In local mode, the app shows *only* explicitly published snapshots. It does not tap into an assistant, infer work, or provide a continuous telemetry stream. If an active snapshot is over two minutes old, the interface warns that the work may already be finished.
- **A small stack:** an orthographic Canvas 2D scene, vanilla JavaScript and CSS, and an optional Python standard-library bridge. No textures, imported models, hosted fonts, telemetry or build step. Selecting an agent works from both the scene and the roster; motion respects the reduced-motion setting.

### Optional local snapshot mode

On macOS or Linux, from this directory (Python 3.9+):

```sh
python3 bridge.py start --open --port 0
```

The bridge picks a free port, prints its local address, and opens the browser. Start with the **Demo** button, or publish a fictional example to **My island** in another terminal:

```sh
python3 example_snapshot.py | python3 bridge.py publish -
python3 bridge.py status
python3 bridge.py stop
```

The browser checks the local bridge every two seconds while visible. The bridge binds to loopback only; the browser cannot write a snapshot. Only deliberately chosen short descriptions belong in a snapshot. Logs, prompts, access keys and live workspace data are not part of this portfolio. Generated state stays in the ignored `.island/` directory. Do not expose the local server through a public tunnel.

### Verification

```sh
python3 -m unittest -v test_bridge
```

The tests cover JSON validation, capacity and timestamp rules, atomic state replacement, concurrent reads, the read-only API and daemon lifecycle. They work in temporary directories; they do not use your own log.

**My role:** I chose the pool-and-ladder metaphor after seeing a public example by ts_den_. I specified the separation of real assignments from simulations and reviewed how the scene conveyed a working team. The scene, bridge and tests were implemented independently with AI assistance; no assets or code from the reference were used. This is an independent personal prototype.
