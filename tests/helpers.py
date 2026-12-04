"""Fake LangChain chain: records what would be sent to OpenAI / Claude.
Lets the governance tests run in CI without API keys, Redis or the old LangChain."""


class FakeChain:
    def __init__(self, answer="(stub LLM) Here are the matching products from our catalogue."):
        self.answer = answer
        self.calls = []

    def __call__(self, inputs):
        self.calls.append(inputs)
        return {"question": inputs["question"], "answer": self.answer}
