import unittest
from unittest.mock import patch
from dma_agentcore.cli import main

class CLITests(unittest.TestCase):
    def test_dry_run(self):
        with patch("sys.argv", ["cli", "--model", "test", "--base-url", "https://example.com/v1"]), patch("dma_agentcore.cli.gateway_model") as factory:
            main()
            factory.assert_not_called()
