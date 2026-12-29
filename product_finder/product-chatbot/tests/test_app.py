import unittest

from app import create_app


class ChatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = create_app().test_client()

    def ask(self, message, sid):
        return self.client.post("/api/chat", json={"message": message, "session_id": sid}).get_json()

    def test_budget_and_category(self):
        items = self.ask("phone under 20000", "a")["products"]
        self.assertTrue(items)
        for p in items:
            self.assertEqual(p["category"], "Smartphone")
            self.assertLessEqual(p["price_inr"], 20000)

    def test_context_and_cheaper(self):
        first = self.ask("laptop under 60000", "b")["products"]
        second = self.ask("show cheaper", "b")["products"]
        for p in second:
            self.assertEqual(p["category"], "Laptop")
            self.assertLess(p["price_inr"], min(x["price_inr"] for x in first))

    def test_model_lookup(self):
        items = self.ask("tell me about Nord Buds 4 Pro", "c")["products"]
        self.assertEqual([p["model"] for p in items], ["Nord Buds 4 Pro"])

    def test_no_match_and_unsupported(self):
        self.assertEqual(self.ask("laptop under 5000", "d")["products"], [])
        self.assertEqual(self.ask("show me a tv", "e")["products"], [])

    def test_empty_message(self):
        self.assertEqual(self.client.post("/api/chat", json={"message": " "}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
