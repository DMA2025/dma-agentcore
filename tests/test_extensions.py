import unittest
from unittest.mock import Mock
from dma_agentcore.memory import Memory
from dma_agentcore.providers import OpenAIModel, GeminiModel, ClaudeModel

class ExtensionTests(unittest.TestCase):
    def test_memory(self):
        m = Memory(1)
        m.add("user", "first")
        m.add("assistant", "second")
        self.assertEqual(m.snapshot()[0].content, "second")
        m.clear()
        self.assertEqual(m.snapshot(), ())
    def test_invalid_role(self):
        with self.assertRaises(ValueError):
            Memory().add("invalid", "text")
    def test_openai(self):
        c = Mock()
        c.responses.create.return_value.output_text = "ok"
        self.assertEqual(OpenAIModel(c, "test")("hello"), "ok")
        c.responses.create.assert_called_once_with(model="test", input="hello")
    def test_gemini(self):
        c = Mock()
        c.models.generate_content.return_value.text = "ok"
        self.assertEqual(GeminiModel(c, "test")("hello"), "ok")
    def test_claude(self):
        c = Mock()
        c.messages.create.return_value.content = [Mock(type="text", text="ok")]
        self.assertEqual(ClaudeModel(c, "test")("hello"), "ok")
