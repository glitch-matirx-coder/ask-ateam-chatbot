"""Offline plumbing checks with simulated SDK responses; not LLM quality tests."""
import unittest
from types import SimpleNamespace as NS
from chatbot import Chatbot, ChatError

class FakeClient:
    def __init__(self, failures=0):
        self.calls = []
        self.failures = failures
        self.chat = NS(completions=NS(create=self.create))
    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.failures:
            self.failures -= 1
            e = RuntimeError("mock rate limit")
            e.status_code = 429
            raise e
        return NS(model="fake", choices=[NS(message=NS(content="Mock answer"))],
                  usage=NS(prompt_tokens=100, completion_tokens=10))

class Check(unittest.TestCase):
    def test_history_reset_and_prompt(self):
        client = FakeClient()
        bot = Chatbot("cloud", client=client, model="mock:free")
        self.assertIn("<company_info>", bot.system)
        self.assertIn("Thejaswini Building", bot.system)
        bot.ask("first")
        bot.ask("follow-up")
        self.assertEqual([m["role"] for m in client.calls[-1]["messages"]],
                         ["system","user","assistant","user"])
        self.assertEqual(client.calls[-1]["temperature"], 0.2)
        bot.reset()
        self.assertEqual(len(bot.history), 1)
    def test_retry(self):
        client = FakeClient(3)
        waits = []
        bot = Chatbot("cloud", client=client, model="mock:free", sleep=waits.append)
        self.assertEqual(bot.ask("Hello").text, "Mock answer")
        self.assertEqual(waits, [1,2,4])
    def test_failed_turn_not_saved(self):
        bot = Chatbot("cloud", client=FakeClient(4), model="mock:free", sleep=lambda _:None)
        with self.assertRaises(ChatError):
            bot.ask("Hello")
        self.assertEqual(len(bot.history), 1)
    def test_paid_model_blocked(self):
        with self.assertRaises(ChatError):
            Chatbot("cloud", client=FakeClient(), model="paid-model")
    def test_local(self):
        def fake_chat(**kwargs):
            self.assertFalse(kwargs["think"])
            self.assertEqual(kwargs["options"]["num_predict"],700)
            return NS(model="qwen3:4b",message=NS(content="Mock answer"),prompt_eval_count=100,eval_count=10)
        bot = Chatbot("local", client=NS(chat=fake_chat), model="qwen3:4b")
        self.assertEqual(bot.ask("Hello").output_tokens,10)

if __name__ == "__main__":
    unittest.main()
