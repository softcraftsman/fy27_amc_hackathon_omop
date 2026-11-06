"""Offline tests for the bounded Fabric evaluation definition."""

import ast
import base64
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
spec = importlib.util.spec_from_file_location("evaluate_agents", TOOLS / "evaluate_agents.py")
evaluation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluation)


class EvaluationTests(unittest.TestCase):
    def test_demo_run_enables_inline_installation_without_high_concurrency(self):
        request = evaluation.run_request()
        self.assertEqual(request["parameters"], [
            {"name": "_inlineInstallationEnabled", "type": "Boolean", "value": True},
        ])
        self.assertFalse(request["executionData"]["computeConfiguration"]["highConcurrencyModeOptions"]["enabled"])

    def test_reviewed_terminal_run_can_be_followed_without_erasing_receipt(self):
        api = Mock()
        api.get.return_value = {"id": "failed-job", "status": "Failed"}
        api.pages.return_value = [api.get.return_value]
        receipts = {"initial-review": {"job_id": "failed-job"}}
        evaluation.review_previous_runs(api, "jobs", receipts, "initial-review")
        self.assertEqual(receipts, {"initial-review": {"job_id": "failed-job"}})
        api.get.return_value = {"id": "failed-job", "status": "InProgress"}
        with self.assertRaises(evaluation.deploy.DeploymentError):
            evaluation.review_previous_runs(api, "jobs", receipts, "initial-review")

    def test_new_run_rejects_missing_review_or_ambiguous_or_untracked_jobs(self):
        api = Mock()
        api.get.return_value = {"id": "old", "status": "Failed"}
        api.pages.return_value = [{"id": "untracked", "status": "Completed"}]
        for receipts, reviewed in [
            ({"initial": {"job_id": "old"}}, None),
            ({"initial": {}}, "initial"),
            ({"initial": {"job_id": "old"}}, "initial"),
        ]:
            with self.subTest(receipts=receipts, reviewed=reviewed):
                with self.assertRaises(evaluation.deploy.DeploymentError):
                    evaluation.review_previous_runs(api, "jobs", receipts, reviewed)

    def test_definition_binds_only_isolated_evaluation_lakehouse(self):
        config = {"workspace_id": "destination", "questions": evaluation.QUESTIONS}
        definition = evaluation.definition(config, "evaluation-lakehouse")
        notebook = json.loads(base64.b64decode(definition["parts"][0]["payload"]))
        binding = notebook["metadata"]["dependencies"]["lakehouse"]
        self.assertEqual(binding["default_lakehouse"], "evaluation-lakehouse")
        self.assertEqual(binding["known_lakehouses"], [{"id": "evaluation-lakehouse"}])
        self.assertTrue(all(not cell["outputs"] for cell in notebook["cells"]))

    def test_runtime_queries_both_published_agents_without_management_writes(self):
        tree = ast.parse(evaluation.RUNTIME)
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
        evaluations = [node for node in calls if isinstance(node.func, ast.Name)
                       and node.func.id == "evaluate_data_agent"]
        self.assertEqual(len(evaluations), 1)
        keywords = {keyword.arg: keyword.value for keyword in evaluations[0].keywords}
        self.assertEqual(ast.literal_eval(keywords["data_agent_stage"]), "production")
        self.assertIn("critic_prompt", keywords)
        management = {"publish", "create_data_agent", "delete_data_agent", "updateDefinition"}
        self.assertFalse(any(isinstance(node.func, ast.Attribute) and node.func.attr in management
                             or isinstance(node.func, ast.Name) and node.func.id in management for node in calls))
        prints = [node for node in calls if isinstance(node.func, ast.Name) and node.func.id == "print"]
        self.assertEqual(len(prints), 1)
        self.assertNotIn("actual_answer", ast.unparse(prints[0]))


if __name__ == "__main__":
    unittest.main()
