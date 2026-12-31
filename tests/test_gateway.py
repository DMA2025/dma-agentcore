import unittest
from unittest.mock import patch
from dma_agentcore.gateway import gateway_model

class GatewayTests(unittest.TestCase):
    def test_insecure_url(self):
        with self.assertRaises(ValueError):
            gateway_model("http://example.com", "test")
    def test_missing_key(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(RuntimeError):
                gateway_model("https://example.com/v1", "test")
