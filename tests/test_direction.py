"""Exercise the 18 second rehearsal and deliberate edits without a media renderer."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_direction
import check_director_plan
import check_story_lineage


def load(name):
    return json.loads((ROOT / "templates" / (name + ".example.json")).read_text("utf-8-sig"))


class DirectionTests(unittest.TestCase):
    def setUp(self):
        self.args = [load(name) for name in ("direction", "storyboard", "story_actions",
                                            "continuity_matrix", "director_plan", "beatgrid")]
        self.direction, self.board, self.story, self.matrix, self.director, self.grid = self.args
        self.plan = load("dramatization_plan")
        self.shots = self.board["shots"]
        self.event = self.direction["events"][0]
        self.cue = self.direction["captions"][0]
        self.sound = self.director["sound_design"]

    def check_failure(self, reason):
        errors, _ = check_direction.validate(*self.args)
        self.assertIn(reason, "\n".join(errors))

    def lineage(self):
        return check_story_lineage.validate(self.story, self.plan, self.board)[0]

    def test_full_rehearsal(self):
        self.assertEqual([s["duration"] for s in self.shots], [2, 2, 2, 2, 4, 2, 4])
        self.assertEqual(self.lineage(), [])
        self.assertEqual(check_director_plan.validate(self.director, self.grid), ([], []))
        self.assertEqual(check_direction.validate(*self.args), ([], []))

    def test_reversed_action_preserves_words(self):
        self.plan["beats"][0]["visible_action"] += "，但没有飞出"
        self.assertIn("locked visible_action", "\n".join(self.lineage()))

    def test_changed_cause(self):
        self.story["beats"][0]["causes_next"] = "B03"
        self.assertIn("causes_next", "\n".join(self.lineage()))

    def test_duplicate_shot(self):
        self.shots.append(self.shots[0])
        self.assertTrue(self.lineage())

    def test_shuffled_shots(self):
        self.shots.reverse()
        self.assertTrue(self.lineage())

    def test_shot_endpoint(self):
        self.shots[0]["state_change"] = "白环在槽内→白环消失"
        self.check_failure("approved after_state")

    def test_stale_matrix(self):
        self.matrix["pairs"][0]["carried_anchor"] = "错误地跳到接收槽"
        self.check_failure("stale continuity")

    def test_short_caption(self):
        self.cue["end_s"] = 2
        self.check_failure("readable duration")

    def test_cue_disagrees_with_shot(self):
        self.cue["text"] = "这段字幕忘了同步"
        self.check_failure("copy_lines mismatch")

    def test_production_note(self):
        self.cue["text"] = "镜号 S01 · 微距"
        for s in self.shots[:2]:
            s["copy_lines"] = [self.cue["text"]]
        self.check_failure("production note")
        self.cue["editorial_reason"] = "本段展示拍摄清单原件"
        self.assertEqual(check_direction.validate(*self.args)[0], [])

    def test_unreadable_stack(self):
        self.cue["text"] = "第\n二\n句"
        self.check_failure("two simultaneous")

    def test_no_trigger(self):
        self.event["without_trigger"] = self.event["result"]
        self.check_failure("no-trigger prediction")

    def test_delayed_trigger(self):
        self.event["trigger_s"] = 10
        self.check_failure("precede result")

    def test_result_off_beat(self):
        self.event["result_s"] = 9.5
        self.check_failure("change_events on a downbeat")

    def test_no_proof_in_sample(self):
        self.direction["events"].pop(0)
        self.check_failure("first five shots")

    def test_unplanned_effect(self):
        self.shots[4]["sfx"].append({"time_offset": 0})
        self.check_failure("SFX present when disabled")
        self.sound["sfx"].append({"time_sec": 8})
        self.assertTrue(check_director_plan.validate(self.director)[0])
        self.sound.update(sfx_enabled=True, sfx_layers=["mechanical"], per_beat_max_primary_sfx=1)
        self.assertFalse(check_director_plan.validate(self.director)[0])
        self.assertFalse(check_direction.validate(*self.args)[0])
        self.sound["sfx"][0]["time_sec"] = 8.6
        self.check_failure("off downbeat")

    def test_corrupt_time(self):
        self.event["trigger_s"] = float("nan")
        self.check_failure("precede result")

    def test_caption_without_an_event(self):
        self.shots[4]["change_events"] = [e for e in self.shots[4]["change_events"] if e["time_sec"] != 10]
        self.direction["captions"][3]["start_s"] = 10
        self.check_failure("caption onset missing")

    def test_missing_risk_and_trial(self):
        self.event["risk"] = " "
        self.event["trial"] = ""
        self.check_failure(".risk")
        self.check_failure(".trial")

    def test_first_cut_before_music(self):
        self.grid["downbeats"].pop(0)
        self.check_failure("off-beat cut")

    def test_unmapped_director_shot(self):
        self.director["narrative"]["beats"][1]["shot_ids"] = ["S01"]
        self.check_failure("do not match storyboard in order")

    def test_missing_schedule(self):
        del self.shots[0]["change_events"]
        self.check_failure("change_events")


if __name__ == "__main__":
    unittest.main()
