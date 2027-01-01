import unittest

from dma_agentcore import Agent

try:
    from fastapi.testclient import TestClient
    from dma_agentcore.api import create_app
except ModuleNotFoundError as exc:
    if exc.name not in {"fastapi", "httpx"}:
        raise
    TestClient = None


@unittest.skipIf(TestClient is None, "Install .[api,test]")
class ApiTests(unittest.TestCase):
    def setUp(self):
        self.token = "a" * 40
        self.headers = {"Authorization": "Bearer " + self.token}
        self.agent = Agent(str.upper)
        self.client = TestClient(create_app(self.agent, self.token))
        self.addCleanup(self.client.close)

    def test_health(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})

    def test_bad_auth(self):
        for headers in ({}, {"Authorization": "Bearer incorrect"}):
            self.assertEqual(self.client.post("/v1/run", headers=headers).status_code, 401)
        with self.assertRaises(ValueError):
            create_app(self.agent, "weak")

    def test_run(self):
        result = self.client.post("/v1/run", headers=self.headers, json={"prompt": "hello"})
        self.assertEqual(result.json(), {"output": "HELLO"})
        self.assertEqual(result.headers["cache-control"], "no-store")

    def test_reject_overrides(self):
        for body in ({"prompt": " "}, {"prompt": "x", "tools": ["send"]},
                     {"prompt": "x", "base_url": "https://example.org"}, {"prompt": 5}):
            result = self.client.post("/v1/run", headers=self.headers, json=body)
            self.assertEqual(result.status_code, 422)

    def test_size_and_format(self):
        result = self.client.post("/v1/run", headers=self.headers, json={"prompt": "x"*40000})
        self.assertEqual(result.status_code, 413)
        self.assertEqual(self.client.post("/v1/run", headers=self.headers, content="x").status_code, 415)

    def test_errors_are_generic(self):
        def fail(prompt):
            raise RuntimeError("private-message")

        self.agent.model = fail
        result = self.client.post("/v1/run", headers=self.headers, json={"prompt": "input"})
        self.assertEqual(result.status_code, 502)
        self.assertNotIn("private-message", result.text)
