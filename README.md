# ClashAI

A research project that trains a Clash Royale agent for the X-Bow control deck ("icebow") in a fast
simulator. It starts from imitation learning on professional replays and improves with self-play
reinforcement learning. Not affiliated with or endorsed by Supercell.

Results are in [RESULTS.md](RESULTS.md).

## What is here

| Path | What it is |
| :--- | :--------- |
| `pipeline/` | Observation contract, imitation dataset and model, PPO trainer (`rl_royale.py`), evaluation (`e1_eval.py`), scoring and gates. |
| `icebow/`, `hogeq/` | Deck configuration, card data and the small `clashrl` helper package. |
| `tools/` | Public replay download and dataset helpers. |

## Simulator

The code in this repository trains and evaluates on the public [RoyaleSim](https://pypi.org/project/royalesim/) package.
Some models in RESULTS.md were trained with other engines, which are not part of this repository.

In this code the observation holds only what a player can see. The opponent's hand, next card and elixir are never
fed to a model; opponent elixir is estimated from public events (`pipeline/opp_elixir_count.py`).

## Running

Python 3.12+ (`royalegym` and the current numpy wheels require it; `requirements.txt` holds the version ranges).
Commands below are POSIX; on Windows a venv puts them in `.venv\Scripts\` instead of `.venv/bin/`.

```
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt          # + pytest if you want to run the tests: requirements-dev.txt

export ROYALE_RUNTIME=unpinned-linux    # use the RoyaleSim and RoyaleGym installed in this venv
```

### Tests

```
python -m pytest -q
```

This is the offline lane CI runs (`.github/workflows/tests.yml`): no GPU, no engine, no datasets. Anything that needs
torch, a pinned RoyaleSim runtime, or data that is not in this repository skips itself instead of erroring, so the suite
is green on a clean checkout and reports exactly what it could not exercise. With the full `requirements.txt` installed
the same command also runs the model and simulator tests.

### Training and evaluation

```
# reinforcement learning on the simulator: --smoke runs a tiny check, key=value overrides pipeline/rl_royale.yaml
python -m pipeline.rl_royale --config pipeline/rl_royale.yaml --run smoke --smoke

# paired evaluation of a checkpoint
python -m pipeline.e1_eval --help
```

These are not covered by CI: checkpoints and datasets are not in this repository, so training needs an initial checkpoint
and a replay pool of your own (see the `init` and `pool` keys in `pipeline/rl_royale.yaml`), and the simulator path needs
a pinned RoyaleSim build (see `pipeline/royale_runtime.py`). `tools/` downloads a public replay set.

Paths such as `research/ext/` and `icebow/data/` are referenced by the configs but are deliberately not committed; the
`scratchpad/` files that *are* tracked (the pinned runtime manifests and the league deck list) are the exceptions.

