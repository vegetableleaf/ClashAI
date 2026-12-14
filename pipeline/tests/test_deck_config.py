"""Offline tests for the deck facts in pipeline/decks/*.yaml and the BoardWarp they name.

    python -m unittest pipeline.tests.test_deck_config -v

Why this file exists: `pipeline/decks/*.yaml` point `config:` at a per-deck config.yaml that feeds
`pipeline/obs_contract.py:board_warp()`. Every placement, label and reward goes through that warp, and
nothing tested it -- the decks shipped pointing at a config.yaml that was not in the tree, so the whole
observation path raised FileNotFoundError on a clean checkout while the deck itself loaded fine.

No engine, no torch: BoardWarp + CardDB are plain Python from the deck's `src_dir`.
"""
from __future__ import annotations

import tempfile
import unittest
import warnings
from dataclasses import replace
from pathlib import Path

import yaml

from pipeline import obs_contract as OC

DECKS = sorted(p for p in (OC.REPO / "pipeline" / "decks").glob("*.yaml"))


class DeckFactsTests(unittest.TestCase):
    def test_each_deck_yaml_loads_with_8_cards(self):
        self.assertTrue(DECKS, "no deck yamls found")
        for p in DECKS:
            with self.subTest(deck=p.name):
                d = OC.load_deck(p)
                self.assertEqual(len(d.cards), 8)
                self.assertEqual(len(set(d.card_ids)), 8, "two slots share a vocab id")

    def test_each_deck_points_at_files_that_exist(self):
        for p in DECKS:
            with self.subTest(deck=p.name):
                d = OC.load_deck(p)
                self.assertTrue(d.config.is_file(), f"{p.name}: config: {d.config} does not exist")
                self.assertTrue((d.config.parent / "cards.yaml").is_file())   # mine_classes' CardDB
                self.assertTrue(d.src_dir.is_dir(), f"{p.name}: src_dir {d.src_dir} does not exist")

    def test_each_deck_config_parses_and_keeps_the_board_geometry(self):
        for p in DECKS:
            with self.subTest(deck=p.name):
                cfg = yaml.safe_load(OC.load_deck(p).config.read_text(encoding="utf-8")) or {}
                board = (cfg.get("sim") or {}).get("board") or {}
                # The board is 18x32 tiles at the engine's own tile positions; a config that disagrees
                # would silently change every coordinate the observation is built from.
                self.assertEqual(board.get("tiles_x"), OC.TILES_X)
                self.assertEqual(board.get("tiles_y"), OC.TILES_Y)
                self.assertEqual(tuple(board.get("king_tile", ())), OC.KING_TILE)
                self.assertEqual(tuple(board.get("princess_tile", ())), OC.PRINCESS_TILE)
                # action.grid is part of the checkpoint's contract; the deck config must not set it.
                self.assertNotIn("grid", cfg.get("action") or {})

    def test_board_warp_is_invertible_over_the_playfield(self):
        for p in DECKS:
            with self.subTest(deck=p.name):
                d = OC.load_deck(p)
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", RuntimeWarning)      # anchors may be uncalibrated
                    w = OC.board_warp(d)
                for i in range(9):
                    for j in range(9):
                        bx, by = 0.05 + 0.9 * i / 8, 0.05 + 0.9 * j / 8
                        fx, fy = w.board_to_frame(bx, by)
                        rx, ry = w.frame_to_board(fx, fy)
                        self.assertAlmostEqual(rx, bx, delta=2e-3, msg=f"{p.name} x at {(bx, by)}")
                        self.assertAlmostEqual(ry, by, delta=2e-3, msg=f"{p.name} y at {(bx, by)}")

    def test_mine_classes_covers_the_deck_and_the_spawn_closure(self):
        for p in DECKS:
            with self.subTest(deck=p.name):
                d = OC.load_deck(p)
                mine = OC.mine_classes(d)
                for c in d.cards:
                    self.assertIn(OC.vocab.base_key(c), mine, f"{p.name}: own card {c} not in mine_classes")
                self.assertNotIn("goblin_barrel", mine)                  # neither deck holds it


class BoardWarpConfigTests(unittest.TestCase):
    """The two modes: anchors present = calibrated, absent = affine fallback (and it says so)."""

    def _cfg(self, body: dict) -> Path:
        tmp = tempfile.TemporaryDirectory(prefix="deck_cfg_")
        self.addCleanup(tmp.cleanup)
        p = Path(tmp.name) / "config.yaml"
        p.write_text(yaml.safe_dump(body), encoding="utf-8")
        return p

    def test_missing_config_names_the_file_instead_of_crashing_in_read_text(self):
        deck = replace(OC.load_deck("icebow"), config=Path("/nonexistent/config.yaml"))
        with self.assertRaises(FileNotFoundError) as cm:
            OC.board_warp(deck)
        self.assertIn("/nonexistent/config.yaml", str(cm.exception))

    def test_unanchored_config_warns_that_the_warp_is_affine(self):
        deck = replace(OC.load_deck("icebow"), config=self._cfg({"env": {"arena_region": [0.0, 0.0, 1.0, 1.0]}}))
        with warnings.catch_warnings(record=True) as got:
            warnings.simplefilter("always")
            w = OC.board_warp(deck)
        self.assertFalse(w.ok)
        self.assertTrue(any(issubclass(x.category, RuntimeWarning) for x in got), "affine fallback must warn")

    def test_anchored_config_builds_a_calibrated_warp_without_warning(self):
        towers = {"my_towers": [[0.2, 0.7], [0.8, 0.7], [0.5, 0.9]],
                  "enemy_towers": [[0.25, 0.15], [0.75, 0.15], [0.5, 0.05]]}
        deck = replace(OC.load_deck("icebow"), config=self._cfg({"env": towers}))
        with warnings.catch_warnings(record=True) as got:
            warnings.simplefilter("always")
            w = OC.board_warp(deck)
        self.assertTrue(w.ok)
        self.assertEqual([x for x in got if issubclass(x.category, RuntimeWarning)], [])


if __name__ == "__main__":
    unittest.main()
