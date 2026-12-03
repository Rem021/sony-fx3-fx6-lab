"""Offline checks for the menu evidence contract."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import menu_roundtrip as flow
import menu_history as history


class TestMenuRoundtrip(unittest.TestCase):
    def setUp(self):
        self.replay = flow.Replay([])

    def frame(self, step):
        known = {10: flow.PAINT_LOOK, 21: flow.PAINT_LOOK, 14: "3", 15: "2", 16: "5"}
        return {"frame_sha256": known.get(step, str(step)), "nonzero_pixels": 100}

    def step(self, index, frame=None):
        key, _, expected = flow.STEPS[index]
        hold = 1300 if index in (5, 16) else 120
        capture = frame or self.frame
        self.replay.consume(f"FX6_KEY_INJECT step={index} phase=press key={key:#06x} "
                            f"hold_ms={hold} rc=0 blit=10", capture)
        self.replay.consume(f"FX6_KEY_INJECT step={index} phase=release key={key:#06x} "
                            "gap_ms=2500 rc=0 blit=11", capture)
        for slot in range(7):
            kind, sid = ("none", 0)
            if expected is not None and slot == expected[0]:
                kind, sid = expected[1:]
            self.replay.consume(f"FX6_PRESENTER_SLOT idx={slot} tag=after_key "
                                f"obj=ignored rtti={kind} sid={sid:#x}", capture)

    def test_complete_roundtrip(self):
        for index in range(len(flow.STEPS)):
            self.step(index)
        self.replay.consume(f"FX6_KEY_INJECT_DONE count={len(flow.STEPS)}", self.frame)
        self.assertTrue(self.replay.done)
        self.assertEqual(len(self.replay.checkpoints), len(flow.STEPS))
        self.assertEqual(self.replay.checkpoints[15]["presenters"][0]["type"], flow.SHOOTING)

    def test_paint_look_reference_matches_reviewed_guest_frame(self):
        historical = flow.runner.REPO / "reports/2026-11-14-round13-fx6-on-fx3-status-4lang-closure/summary.json"
        paint = json.loads(historical.read_text())["runs"]["r13c_menu_3layer_paintlook_schinese"]
        self.assertEqual(paint["gpe0_readback"]["sha256"], flow.PAINT_LOOK)

    def test_input_rejected_before_any_frame(self):
        with self.assertRaisesRegex(flow.ObservationError, "Failed guest event at step 0"):
            self.replay.consume("FX6_KEY_INJECT step=0 phase=press key=0x01ac "
                                "hold_ms=120 rc=-1 blit=0", self.frame)
        self.assertFalse(self.replay.checkpoints)

    def test_user_category_is_not_paint_look(self):
        for index in range(10):
            self.step(index)
        # The sibling replay reached the same layer-3 presenter on User > Base Setting.
        def user_frame(_):
            return {"frame_sha256": "27f11c26", "nonzero_pixels": 437575}

        with self.assertRaisesRegex(flow.ObservationError, "Step 10 differs"):
            self.step(10, user_frame)

    def test_other_hud_frame_rejected_despite_correct_slot(self):
        for index in range(15):
            self.step(index)
        with self.assertRaisesRegex(flow.ObservationError, "Step 15 did not restore the step 2"):
            self.step(15, lambda _: {"frame_sha256": "wrong-hud", "nonzero_pixels": 10})

    def test_guest_stopping_early_does_not_pass(self):
        self.step(0)
        with self.assertRaisesRegex(flow.ObservationError, "Input ended at step 1"):
            self.replay.consume("FX6_KEY_INJECT_DONE count=1", self.frame)
        self.assertFalse(self.replay.done)

    def test_wrong_guest_profile_is_rejected_before_step_zero(self):
        with self.assertRaisesRegex(flow.ObservationError, "reports 14 replay steps, expected 22"):
            self.replay.consume("FX6_KEY_INJECT_START tid=326 count=14 settle_ms=1500", self.frame)
        self.assertFalse(self.replay.checkpoints)

    def test_reviewed_paint_reference_pngs_reconstruct_raw_digest(self):
        reference = history.verify_paint_reference()
        self.assertEqual(reference["gpe0_sha256"], flow.PAINT_LOOK)

    def test_history_requires_guest_completion(self):
        with self.assertRaisesRegex(flow.ObservationError, "lacks a complete, unique replay"):
            history.verify_serial("FX6_KEY_INJECT_START tid=326 count=14 settle_ms=1500")
