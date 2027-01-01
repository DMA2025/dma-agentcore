# Contributing

Start with an issue describing the behavior, Python version and a small example that uses fake data. Create a branch, add a regression test and run the same checks as CI.

```sh
python -m pip install '.[api,test]' build
python -m unittest discover -s tests -v
python examples/triage.py
python -m build
```

Keep core modules usable without optional SDKs. Mock outbound requests in tests. Include public interface changes and any migration steps in your pull request.
