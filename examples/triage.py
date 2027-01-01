"""Route a support ticket offline. No API key or external service."""
from dma_agentcore import Agent, Pipeline


def classify(text: str) -> str:
    if "login" in text or "shiga" in text:
        return "access"
    if "payment" in text or "biya" in text:
        return "billing"
    return "general"


queues = {"access": "Account support", "billing": "Payments", "general": "Support"}
router = Pipeline([Agent(str.casefold), Agent(classify)])
helpdesk = Agent(
    model=router.run,
    tools={"queue": lambda category: queues.get(category, "Support")},
    allowed_tools=frozenset({"queue"}),
)

if __name__ == "__main__":
    category = helpdesk.run("Na kasa shiga asusuna.")
    # Use a controlled mapping instead of dispatching arbitrary model output.
    print(helpdesk.call_tool("queue", category=category))
