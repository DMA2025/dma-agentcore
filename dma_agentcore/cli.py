"""Local smoke-test command for a configured gateway."""
import argparse
import os
from .gateway import gateway_model

def main():
    parser = argparse.ArgumentParser(description="DMA AgentCore gateway smoke test")
    parser.add_argument("--model", required=True)
    parser.add_argument("--base-url", default=os.environ.get("ANYLLM_BASE_URL"))
    parser.add_argument("--live", action="store_true", help="Allow one potentially billable API request")
    args = parser.parse_args()
    if not args.base_url:
        parser.error("Set ANYLLM_BASE_URL to a verified provider endpoint")
    if not args.live:
        print("Dry run: no request sent. Use --live after verifying provider terms.")
        return
    model = gateway_model(args.base_url, args.model)
    print(model("Reply with OK only."))

if __name__ == "__main__":
    main()
