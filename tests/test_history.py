import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dma_agentcore import Agent, Memory, Message, Pipeline, SQLiteMemory


class HistoryTests(unittest.TestCase):
    def test_default_keeps_prompt_unchanged(self):
        memory = Memory()
        agent = Agent(str.upper, memory=memory)
        agent.run("one")
        self.assertEqual(agent.run("two"), "TWO")
        self.assertEqual(len(memory.snapshot()), 4)

    def test_replay_is_explicit(self):
        agent = Agent(str, memory=Memory(2), include_history=True)
        agent.run("Sannu")
        second = json.loads(agent.run("Lafiya?"))
        self.assertEqual(second["history"][0], {"role": "user", "content": "Sannu"})
        self.assertEqual(second["prompt"], "Lafiya?")

    def test_no_partial_turn(self):
        for broken in (lambda x: "", lambda x: None, lambda x: "z" * 65537):
            memory = Memory()
            with self.assertRaises(ValueError):
                Agent(broken, memory=memory).run("one")
            self.assertFalse(memory.snapshot())

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            Memory(0)
        with self.assertRaises(ValueError):
            Agent(str, include_history=True)
        with self.assertRaises(TypeError):
            Agent(str, allowed_tools="send")
        with self.assertRaises(ValueError):
            Agent(str).run("   ")

    def test_persistence_and_isolation(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "history.db"
            with SQLiteMemory(path, "a", 2) as a, SQLiteMemory(path, "b'") as b:
                a.record("one", "two")
                b.add("system", "private")
                a.record("three", "four")
                self.assertEqual(b.snapshot(), (Message("system", "private"),))
                b.clear()
                self.assertEqual(b.snapshot(), ())
            with SQLiteMemory(path, "a") as reopened:
                self.assertEqual([m.content for m in reopened.snapshot()], ["three", "four"])

    def test_multithreaded_turns(self):
        with SQLiteMemory(":memory:", "s", 100) as history:
            agent = Agent(str.upper, memory=history)
            with ThreadPoolExecutor(4) as pool:
                list(pool.map(agent.run, [f"item{i}" for i in range(40)]))
            rows = history.snapshot()
            self.assertEqual(len(rows), 80)
            for prompt, reply in zip(rows[::2], rows[1::2]):
                self.assertEqual(prompt.content.upper(), reply.content)

    def test_tool_execution_stays_explicit(self):
        calls = []
        agent = Agent(lambda x: "send", {"send": calls.append})
        self.assertEqual(Pipeline([agent]).run("input"), "send")
        with self.assertRaises(PermissionError):
            agent.call_tool("send")
        self.assertFalse(calls)
