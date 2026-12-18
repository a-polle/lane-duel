# Lane Duel

Watch two strategies defend a pair of gates. Both sides choose a move from the same public board before either move takes effect. Every match produces a JSON Lines log that can be checked independently of the players.

## Run a match

Python 3.10 or newer is enough for offline play. Use a fresh filename for each match.

```sh
python3 duel.py --seed 42 --output example.jsonl
python3 verify.py example.jsonl
```

Rush reinforces the lane with the weaker enemy gate. Counter saves energy while its gates are healthy and responds to damage. The seed breaks ties. Without `--output`, the timestamp goes into the filename. The command refuses to overwrite an existing match.

## Rules

Both sides start with two gates at 14 HP each and two energy. Each turn adds two energy, capped at six. Bank saves energy. The other moves reinforce either the left or right lane.

| Move | Energy | Force |
| --- | ---: | ---: |
| Scout | 1 | 2 |
| Line | 3 | 5 |
| Ram | 5 | 9 |

Opposing forces cancel one for one in each lane. Up to four remaining force is spent damaging the opposite gate each turn. Extra force carries over. Destroying a gate wins. If both sides lose a gate together, or ten turns pass, the higher total remaining HP wins. Equal totals draw.

## Optional local model

With Ollama already running on the same machine, pass `--model NAME` to use an installed model that supports structured output. Requests go to `127.0.0.1:11434`. Each role receives the current public state and its legal moves. A server error or an illegal move stops the match and may leave a partial log. Offline mode makes no network requests. The verifier checks moves and outcomes, independent of how decisions were made.

## Comparing screen recordings

Open `viewer.html` in a modern browser and select two local recordings. Adjust the start sliders to align them, then play them together. The left video supplies audio. Playback ends when the shorter remaining clip finishes. This optional page takes video files. Use `verify.py` for JSON Lines logs.

## Checks

Run `python3 -B -m unittest -v` for deterministic replays across 100 seeds, force and damage calculations, invalid moves, altered logs and a simulated local model response. The viewer was checked in Chrome with two synthetic WebM files. Live model inference depends on your local installation.
