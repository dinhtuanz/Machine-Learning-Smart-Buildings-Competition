"""Regression checks for paired evidence and incumbent promotion."""

from argparse import Namespace
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from gymnasium.spaces import Box
import numpy as np

from research import loop
from research.evaluation import CheckedPolicy


class ActionChecks(unittest.TestCase):
    def test_rejects_values_that_the_upstream_evaluator_would_cast(self):
        spec = {
            "continuous_action": Box(-1, 1, (1,), np.float32),
            "discrete_action": Box(0, 1, (1,), np.int32),
        }
        action = {
            "continuous_action": np.array([0], dtype=np.float32),
            "discrete_action": np.array([1], dtype=np.int32),
        }
        policy = CheckedPolicy(Namespace(get_action=lambda _: action), spec)
        self.assertEqual(policy.get_action(None)["discrete_action"][0], 1)
        for field, bad in (
            ("discrete_action", np.array([0.5])),
            ("continuous_action", np.array([np.nan], dtype=np.float32)),
            ("continuous_action", np.array([1.01], dtype=np.float32)),
        ):
            with self.subTest(field=field, bad=bad), patch.dict(action, {field: bad}):
                with self.assertRaises(ValueError):
                    policy.get_action(None)


class PromotionChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.project = loop.Research()

    def setUp(self):
        temporary = self.enterContext(TemporaryDirectory())
        root = Path(temporary)
        research = root / "research"
        self.state_path = research / "state.json"
        self.enterContext(patch.multiple(
            loop, ROOT=root, RESEARCH=research, STATE=self.state_path, RESULTS=root / "results"
        ))
        self.runner = deepcopy(self.project)
        self.enterContext(patch.object(self.runner, "policy_hash", side_effect=lambda name: name))
        loop.write_json(self.state_path, self.runner.state)
        round_dir = research / "rounds" / self.runner.round
        round_dir.mkdir(parents=True)
        for name in ("plan.md", "report.md"):
            (round_dir / name).write_text("Test only\n", encoding="utf-8")
        self.args = Namespace(
            round=self.runner.round, candidate="test_candidate",
            decision="accepted", reason="Valid test fixture",
        )

    def add_stage(self, stage, holdout_score=0.019):
        steps, cases = self.runner.stages[stage]
        holdout = self.runner.protocol["holdout_building"]
        for case in cases:
            candidate = holdout_score if case.split("/")[0] == holdout else 0.019
            for policy, loss in ((self.runner.incumbent, 0.02), (self.args.candidate, candidate)):
                total_reward = -loss * steps
                loop.write_json(self.runner.result_path(policy, policy, steps, case), {
                    "policy": policy,
                    "policy_source": policy,
                    "benchmark": self.runner.benchmark,
                    "total_steps": steps,
                    "scenario": case,
                    "total_reward": total_reward,
                    "score": abs(total_reward) / steps,
                    "weighted_loss": {"comfort": loss, "energy": 0, "carbon": 0},
                })

    def test_incomplete_stage_cannot_promote(self):
        self.add_stage("smoke")
        with self.assertRaisesRegex(ValueError, "missing paired results"):
            self.runner.close(self.args)
        self.assertEqual(loop.read_json(self.state_path), self.project.state)

    def test_wrong_horizon_cannot_be_used_as_a_pair(self):
        self.add_stage("dev")
        steps, cases = self.runner.stages["dev"]
        policy = self.args.candidate
        path = self.runner.result_path(policy, policy, steps, cases[0])
        row = loop.read_json(path)
        row["total_steps"] = steps - 1
        loop.write_json(path, row)
        with self.assertRaisesRegex(ValueError, "Invalid cached result"):
            self.runner.compare("dev", policy)

    def test_holdout_regression_blocks_promotion_despite_full_improvement(self):
        for stage in loop.STAGES:
            self.add_stage(stage, holdout_score=0.021)
        self.assertLess(self.runner.compare("full", self.args.candidate)["delta"], 0)
        with self.assertRaisesRegex(ValueError, "Holdout regression"):
            self.runner.close(self.args)
        self.assertEqual(loop.read_json(self.state_path), self.project.state)

    def test_complete_improvement_promotes_and_records_all_evidence(self):
        for stage in loop.STAGES:
            self.add_stage(stage)
        with patch("builtins.print"):
            self.runner.close(self.args)
        updated = loop.read_json(self.state_path)
        self.assertEqual(updated["incumbent"], self.args.candidate)
        self.assertEqual(updated["local_full_benchmark"], self.runner.benchmark)
        self.assertEqual(updated["rounds"][-1]["evidence"]["full"]["scenarios"], 30)


if __name__ == "__main__":
    unittest.main()
