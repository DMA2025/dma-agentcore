import unittest
from dma_agentcore import Agent, Pipeline

class CoreTests(unittest.TestCase):
    def test_pipeline(self):
        self.assertEqual(Pipeline([Agent(str.upper), Agent(lambda x: x + "!")]).run("hello"), "HELLO!")

    def test_permission(self):
        agent = Agent(str, {"add": lambda x: x + 1})
        with self.assertRaises(PermissionError):
            agent.call_tool("add", x=2)

    def test_allowed(self):
        agent = Agent(str, {"add": lambda x: x + 1}, frozenset({"add"}))
        self.assertEqual(agent.call_tool("add", x=2), 3)
