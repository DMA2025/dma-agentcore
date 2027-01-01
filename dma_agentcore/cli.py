"""Command line entry point. Network inference is opt-in."""
import argparse
import logging
import os
import sys
from importlib.metadata import PackageNotFoundError, version

from . import Agent, Pipeline
from .gateway import ANYLLM, GatewayError, gateway_model, validate_url


def demo() -> Pipeline:
    """Offline text cleanup and word count."""
    return Pipeline([
        Agent(lambda text: " ".join(text.split())),
        Agent(lambda text: f"{len(text.split())} words | {text}"),
    ])


def main(argv=None):
    try:
        release = version("dma-agentcore")
    except PackageNotFoundError:
        release = "source"
    parser = argparse.ArgumentParser(prog="dma-agentcore")
    parser.add_argument("command", nargs="?", default="check",
                        choices=("demo", "check", "run", "serve"))
    parser.add_argument("--version", action="version", version=release)
    parser.add_argument("--model", default=os.getenv("ANYLLM_MODEL", "gpt-6.3-astra"))
    parser.add_argument("--base-url", default=os.getenv("ANYLLM_BASE_URL", ANYLLM))
    parser.add_argument("--protocol", choices=["chat", "responses"], default="responses")
    parser.add_argument("--limit", type=int, default=512)
    parser.add_argument("--live", action="store_true", help="Allow provider requests")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)
    if args.verbose:
        logging.basicConfig(level=logging.INFO)
    try:
        if args.command == "demo":
            print(demo().run("  Sannu   daga  Damaturu  "))
            return 0
        url = validate_url(args.base_url)
        if args.command == "check" and not args.live:
            print("Dry run. No request sent. Use --live to test one short reply.")
            return 0
        if args.command == "run" and not args.live:
            parser.error("run requires --live and a prompt on stdin")
        agent = demo()
        if args.live:
            agent = Agent(gateway_model(
                url, args.model, protocol=args.protocol,
                max_output_tokens=32 if args.command == "check" else args.limit,
            ))
        if args.command == "serve":
            import uvicorn
            from .api import create_app
            token = os.getenv("DMA_LOCAL_TOKEN", "")
            if not token or token == os.getenv("ANYLLM_API_KEY"):
                parser.error("Set a separate DMA_LOCAL_TOKEN before serving")
            if not 1 <= args.port <= 65535:
                parser.error("Invalid port number")
            app = create_app(agent, token)
            uvicorn.run(app, host="127.0.0.1", port=args.port, access_log=False)
        elif args.command == "run":
            reply = agent.run(sys.stdin.read(65537))
            print("".join(c for c in reply if c.isprintable() or c in "\n\t"))
        elif agent.run("Reply OK only.").strip() != "OK":
            raise GatewayError("Unexpected reply")
        else:
            print("Verified completed OK reply")
    except ImportError:
        print("Install dma-agentcore[api] to serve HTTP.", file=sys.stderr)
        return 2
    except (ValueError, RuntimeError) as exc:
        print(str(exc) if isinstance(exc, GatewayError) else "Invalid configuration or input.",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
