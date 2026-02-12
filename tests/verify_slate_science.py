
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

# Add workspace to path
WORKSPACE_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

from slate.slate_unified_autonomous import UnifiedAutonomousLoop
from slate.slate_arxiv import ArxivClient

class TestSlateScience(unittest.TestCase):
    def test_arxiv_client_import(self):
        """Verify ArxivClient is importable and instantiated."""
        client = ArxivClient()
        self.assertIsNotNone(client)
        print("[+] ArxivClient instantiated")

    def test_autonomous_classification(self):
        """Verify task classification routes 'research' to GAMMA."""
        loop = UnifiedAutonomousLoop()
        
        # Mocking methods to avoid side effects
        loop._load_state = MagicMock(return_value={})
        loop._save_state = MagicMock()
        
        task = {
            "title": "Research recent advances in graph neural networks",
            "description": "Find relevant papers and summarize them.",
            "source": "manual"
        }
        
        classification = loop.classify_task(task)
        print(f"[+] Classification result: {classification}")
        self.assertEqual(classification["agent"], "GAMMA")
        self.assertIn("method", classification)

    @patch("slate.slate_unified_autonomous.UnifiedAutonomousLoop._execute_research_task")
    @patch("slate.slate_unified_autonomous.UnifiedAutonomousLoop._execute_analysis_task")
    def test_execution_routing(self, mock_analysis, mock_research):
        """Verify execute_task routes to _execute_research_task for research keywords."""
        loop = UnifiedAutonomousLoop()
        loop._load_state = MagicMock(return_value={})
        loop._save_state = MagicMock()
        loop._check_scheduling_gate = MagicMock(return_value=(True, "test", {}))
        loop._update_task_status = MagicMock()
        loop.classify_task = MagicMock(return_value={"agent": "GAMMA", "method": "pattern", "confidence": 1.0})
        loop._log = MagicMock()

        # Test Research routing
        task_research = {
            "id": "t1",
            "title": "Research Arxiv papers on LLMs",
            "assigned_to": "GAMMA"
        }
        loop.execute_task(task_research)
        mock_research.assert_called_once()
        mock_analysis.assert_not_called()
        print("[+] Routed to _execute_research_task")

        mock_research.reset_mock()
        mock_analysis.reset_mock()

        # Test Analysis routing
        task_analysis = {
            "id": "t2",
            "title": "Analyze the codebase structure",
            "assigned_to": "GAMMA"
        }
        loop.execute_task(task_analysis)
        mock_analysis.assert_called_once()
        mock_research.assert_not_called()
        print("[+] Routed to _execute_analysis_task")

if __name__ == "__main__":
    unittest.main()
