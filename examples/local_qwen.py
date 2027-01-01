"""Run a local Qwen model in DMA AgentCore. No provider credential required."""
import argparse
import re

from dma_agentcore import Agent

MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"


def build_agent(*, offline=False):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    # Keep checkpoint precision to avoid a float32 copy on CPU.
    options = dict(revision=REVISION, trust_remote_code=False, local_files_only=offline)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, **options)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, dtype="auto", use_safetensors=True, **options
    ).eval()

    @torch.inference_mode()
    def predict(prompt: str) -> str:
        messages = [
            {"role": "system", "content": "You are a careful assistant. Give accurate, concise answers and follow the requested format."},
            {"role": "user", "content": prompt},
        ]
        text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        batch = tokenizer(text, return_tensors="pt", add_special_tokens=False)
        length = batch.input_ids.shape[-1]
        if length > 2048:
            raise ValueError("Keep input under 2048 tokens")
        output = model.generate(**batch, max_new_tokens=128, do_sample=False)
        return tokenizer.decode(output[0, length:], skip_special_tokens=True).strip()

    return Agent(predict)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true", help="Use only cached weights")
    parser.add_argument("--verify", action="store_true", help="Run a fixed integration test")
    parser.add_argument("--serve", action="store_true", help="Start the local AgentCore HTTP server")
    args = parser.parse_args()
    agent = build_agent(offline=args.offline)
    if args.verify:
        answer = agent.run("What is the capital city of Nigeria? Reply with just the city name.")
        print("Geography answer:", ascii(answer[:150]))
        math = agent.run("What is 17 + 25? Answer with a single number.")
        print("Arithmetic answer:", ascii(math[:150]))
        if not re.fullmatch(r"(?:the capital (?:city )?of nigeria is )?abuja[.!]?", answer, re.I):
            raise SystemExit("Unexpected geography answer")
        if math.strip(" .!") != "42":
            raise SystemExit("Unexpected response from local model")
        print("Verified two independent replies")
    elif args.serve:
        import os
        import uvicorn
        from dma_agentcore.api import create_app
        app = create_app(agent, os.environ["DMA_LOCAL_TOKEN"])
        uvicorn.run(app, host="127.0.0.1", port=8080, access_log=False)
    else:
        while True:
            try:
                prompt = input("You > ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if prompt == "/exit":
                break
            if prompt:
                try:
                    answer = agent.run(prompt)
                    print("Qwen >", "".join(c for c in answer if c.isprintable() or c == "\n"))
                except ValueError as exc:
                    print(exc)


if __name__ == "__main__":
    main()
