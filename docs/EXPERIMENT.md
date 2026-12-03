# Human task sources

| Task | Entry point |
| --- | --- |
| Maze | `experiments/human/context/maze/index.html` |
| Melody | `experiments/human/context/melody/index.html` |
| Alternating, Maze first | `experiments/human/context/alternating_maze_first/index.html` |
| Alternating, Melody first | `experiments/human/context/alternating_melody_first/index.html` |
| Prolific No Context | `experiments/human/controls/prolific/letters/index.html` |

The alternating implementations separate configuration, timeline, stimuli, instructions, warm-up, training, test, timer, survey and audio modules. Other implementations embed JavaScript in HTML. Maze SVGs are under `experiments/assets/mazeImages/`; note images and audio accompany the task sources.

The alternating configuration delivers six Maze–Melody training pairs (12 blocks), ten sequences per block and ten-second breaks, followed by an intervening task and later test phases. The Prolific control includes 13 acquisition blocks. Primary analyses select the first ten chronological acquisition blocks and exclude arithmetic/retention records, as specified in [the analysis window](HUMAN_ANALYSIS_WINDOW.md).

Serve the repository root with `python3 -m http.server 8000` and open the desired entry point at `http://localhost:8000/` for inspection. ES modules require an HTTP origin. Full task execution additionally depends on browser libraries and collection integration referenced by the HTML/JavaScript; some dependencies are external or absent locally. A complete offline collection environment is not supplied. Completion redirects in these local copies are disabled. The statistical reproduction commands do not collect participant data.
