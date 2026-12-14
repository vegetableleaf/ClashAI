# tools/

Repo-level command-line tools for the pro-replay (HuggingFace) data path. Run every command from the repo root with the
Python that has `requirements.txt` installed. No paths are hard-coded: each tool finds the repo from its own location.
Default outputs go under the repo-root `data/` folder, which `.gitignore` excludes.

| Tool | What it does | Usage |
|---|---|---|
| `hf_download.py` | Downloads + sha256-checks the 52 replay parquet parts (825 MB) listed in `hf_manifest.json`; resumable, stdlib only. | `python tools/hf_download.py [--dry-run] [--dest data/hf]` |
| `hf_manifest.json` | File list (path, bytes, sha256) of the `VanguardX101/IL_Replay` dataset, read by `hf_download.py`. | -- |
| `hf_to_crawl.py` | Converts the parquet parts into a crawl2-shaped folder (battles.csv, plays_ext.csv, tags.json, dedupe_report.json) for one deck; dedupes against the deck's own crawl if present. Needs `polars` (in `requirements.txt`). | `python tools/hf_to_crawl.py icebow [--hf data/hf/replays] [--out data/hf_crawl/icebow]` |
| `merge_aug.py` | Merges a clean S1 dataset with its degraded twin's train rows (val stays clean). | `python tools/merge_aug.py --clean <npz> --degraded <npz> --out <npz>` |

Offline tests (no network, no engine, temp folders only):

```
python -m pytest -q tools/tests          # or: python -m unittest tools.tests.test_tools
```

`tools/tests/test_tools.py` smoke-tests `--help` for every `*.py` in this folder and checks that this table only names
files that exist, so a tool that is added or removed here cannot drift out of sync with the docs.
