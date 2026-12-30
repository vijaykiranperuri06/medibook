from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import override_settings
from rest_framework.test import APITestCase

from accounts.models import HealthProfile
from pharmacy.models import CartItem

User = get_user_model()


def chat(client, message="", **extra):
    return client.post("/api/assistant/chat/", {"message": message, **extra}, format="json").data


@override_settings(ANTHROPIC_API_KEY="")
class SiriBasicModeTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_data", verbosity=0)

    def setUp(self):
        self.demo = User.objects.get(username="demo")  # diabetes + thyroid, allergic to penicillin
        self.sara = User.objects.get(username="sara")  # no conditions

    def test_emergency_triage_comes_first(self):
        data = chat(self.client, "I have severe chest pain and sweating")
        self.assertTrue(data["urgent"])
        self.assertIn("112", data["reply"])
        self.assertEqual(data["cards"], [])

    def test_self_harm_gets_helpline(self):
        data = chat(self.client, "I want to end my life")
        self.assertTrue(data["urgent"])
        self.assertIn("14416", data["reply"])

    def test_symptom_to_specialist(self):
        data = chat(self.client, "Which doctor should I see for knee pain?")
        doctors = [c for c in data["cards"] if c["type"] == "doctor"]
        self.assertTrue(doctors)
        self.assertTrue(all(d["specialty"] == "Orthopedics" for d in doctors))

    def test_short_words_do_not_false_match(self):
        data = chat(self.client, "I am 30 years old and need help with my booking")
        self.assertFalse(any(c["type"] == "doctor" and c["specialty"] == "ENT" for c in data["cards"]))

    def test_otc_suggestions_are_only_non_prescription(self):
        self.client.force_authenticate(self.sara)
        data = chat(self.client, "I have fever and headache, what medicine can I take?")
        meds = [c["name"] for c in data["cards"] if c["type"] == "medicine"]
        self.assertIn("Paracetamol 650 mg Tablet", meds)
        self.assertIn("pharmacist", data["reply"])  # safety footer

    def test_ibuprofen_skipped_for_kidney_disease(self):
        HealthProfile.objects.filter(user=self.sara).update(kidney_disease=True)
        self.client.force_authenticate(self.sara)
        data = chat(self.client, "back pain medicine please")
        meds = [c["name"] for c in data["cards"] if c["type"] == "medicine"]
        self.assertNotIn("Ibuprofen 400 mg Tablet", meds)
        self.assertIn("kidney disease", data["reply"])

    def test_allergy_respected(self):
        HealthProfile.objects.filter(user=self.sara).update(allergies="Paracetamol")
        self.client.force_authenticate(self.sara)
        data = chat(self.client, "I have fever")
        self.assertNotIn("Paracetamol 650 mg Tablet", [c["name"] for c in data["cards"] if c["type"] == "medicine"])
        self.assertIn("allergy", data["reply"])

    def test_no_medicines_for_children(self):
        data = chat(self.client, "my 3 year old son has fever")
        self.assertFalse([c for c in data["cards"] if c["type"] == "medicine"])
        self.assertTrue(any(c["type"] == "doctor" and c["specialty"] == "Pediatrics" for c in data["cards"]))

    def test_last_prescription_to_cart(self):
        self.client.force_authenticate(self.demo)
        data = chat(self.client, "Add medicines from my last prescription")
        names = [m["name"] for m in data["prescription"]["matches"]]
        self.assertIn("Atorvastatin 10 mg Tablet", names)
        self.assertIn("Pantoprazole 40 mg Tablet", names)
        self.assertTrue(any("Aspirin" in u for u in data["prescription"]["unmatched"]))

        items = [{"medicine_id": m["medicine_id"], "quantity": m["quantity"]} for m in data["prescription"]["matches"]]
        res = self.client.post("/api/cart/bulk/", {"items": items}, format="json")
        self.assertEqual(len(res.data["added"]), len(items))
        self.assertEqual(CartItem.objects.filter(user=self.demo).count(), len(items))

    def test_attached_prescription_text_with_ocr_typos(self):
        self.client.force_authenticate(self.sara)
        text = "Rx\nTab. Paracetamol 650mg  1-0-1 x 5 days\nTab Cetrizine 10 mg at night qty 2\nSyp. Unknownium 5ml"
        data = chat(self.client, "", attachment_text=text)
        matches = {m["name"]: m for m in data["prescription"]["matches"]}
        self.assertIn("Paracetamol 650 mg Tablet", matches)
        self.assertIn("Cetirizine 10 mg Tablet", matches)  # matched despite the typo
        self.assertEqual(matches["Cetirizine 10 mg Tablet"]["quantity"], 2)
        self.assertTrue(data["prescription"]["unmatched"])
        self.assertEqual(matches["Paracetamol 650 mg Tablet"]["quantity"], 1)  # "x 5 days" is a duration, not a quantity

    def test_order_status_and_faq(self):
        self.client.force_authenticate(self.demo)
        self.assertIn("Order", chat(self.client, "where is my order?")["reply"])
        self.assertIn("refund", chat(self.client, "how do refunds work").get("reply", "").lower())

    def test_guest_cannot_bulk_add(self):
        self.assertIn(self.client.post("/api/cart/bulk/", {"items": []}, format="json").status_code, (401, 403))


@override_settings(ANTHROPIC_API_KEY="")
class SiriLanguageTests(APITestCase):
    """Hindi & Telugu: native script, romanised words, emergencies and replies in the same language."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_data", verbosity=0)

    def setUp(self):
        self.client.force_authenticate(User.objects.get(username="sara"))

    def meds(self, data):
        return [c["name"] for c in data["cards"] if c["type"] == "medicine"]

    def docs(self, data):
        return [c["specialty"] for c in data["cards"] if c["type"] == "doctor"]

    def test_hindi_script(self):
        data = chat(self.client, "मुझे बुखार और सिर दर्द है, क्या दवा लूं?")
        self.assertEqual(data["lang"], "hi")
        self.assertIn("Paracetamol 650 mg Tablet", self.meds(data))
        self.assertIn("फ़ार्मासिस्ट", data["reply"])  # Hindi safety footer

    def test_romanised_hindi(self):
        data = chat(self.client, "mujhe 3 din se bukhar hai")
        self.assertEqual(data["lang"], "hi")
        self.assertIn("Paracetamol 650 mg Tablet", self.meds(data))

    def test_telugu_script_doctor(self):
        data = chat(self.client, "మోకాలు నొప్పికి ఏ డాక్టర్?")
        self.assertEqual(data["lang"], "te")
        self.assertTrue(self.docs(data))
        self.assertTrue(all(s == "Orthopedics" for s in self.docs(data)))
        self.assertIn("ఎముకల వైద్యుడు", data["reply"])

    def test_romanised_telugu(self):
        data = chat(self.client, "naku jvaram mariyu daggu undi")
        self.assertEqual(data["lang"], "te")
        self.assertIn("Cough Syrup 100 ml", self.meds(data))

    def test_hindi_and_telugu_emergencies(self):
        hi = chat(self.client, "पापा के सीने में दर्द हो रहा है")
        self.assertTrue(hi["urgent"])
        self.assertIn("112", hi["reply"])
        self.assertEqual(hi["lang"], "hi")
        te = chat(self.client, "నాకు చనిపోవాలని ఉంది")
        self.assertTrue(te["urgent"])
        self.assertIn("14416", te["reply"])

    def test_native_quick_replies_work(self):
        self.client.force_authenticate(User.objects.get(username="demo"))
        data = chat(self.client, "मेरी पिछली पर्ची से दवाइयाँ जोड़ें")
        self.assertTrue(data["prescription"]["matches"])
        data = chat(self.client, "నా ఆర్డర్ ఎక్కడ ఉంది?")
        self.assertIn("#", data["reply"])
        self.assertEqual(data["lang"], "te")

    def test_selected_language_wins(self):
        data = chat(self.client, "I have acidity", lang="te")
        self.assertEqual(data["lang"], "te")
        self.assertIn("ఎసిడిటీ", data["reply"])

    def test_no_false_match_inside_words(self):
        data = chat(self.client, "मेरी दुकान कहाँ है")  # 'दुकान' contains 'कान' (ear)
        self.assertNotIn("ENT", self.docs(data))


@override_settings(ANTHROPIC_API_KEY="sk-test", ASSISTANT_MODEL="claude-test")
class SiriAIModeTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_data", verbosity=0)

    def _fake(self, *responses):
        calls = iter(responses)

        def post(url, headers=None, json=None, timeout=None):
            resp = mock.Mock()
            resp.status_code = 200
            resp.json.return_value = next(calls)
            post.sent.append(json)
            return resp

        post.sent = []
        return post

    def test_tool_loop_returns_cards_from_our_database(self):
        fake = self._fake(
            {"stop_reason": "tool_use", "content": [{"type": "tool_use", "id": "t1", "name": "find_doctors", "input": {"specialty": "Dermatology"}}]},
            {"stop_reason": "end_turn", "content": [{"type": "text", "text": "A dermatologist can help with that rash."}]},
        )
        with mock.patch("assistant.llm.requests.post", side_effect=fake):
            data = chat(self.client, "I have an itchy rash on my arm for a week")
        self.assertEqual(data["mode"], "ai")
        self.assertIn("dermatologist", data["reply"])
        self.assertTrue(all(c["specialty"] == "Dermatology" for c in data["cards"]))
        self.assertEqual(fake.sent[0]["model"], "claude-test")
        self.assertEqual(fake.sent[1]["messages"][-1]["content"][0]["type"], "tool_result")

    def test_falls_back_to_basic_mode_on_api_error(self):
        bad = mock.Mock(status_code=500, text="boom")
        with mock.patch("assistant.llm.requests.post", return_value=bad):
            data = chat(self.client, "which doctor for tooth pain")
        self.assertEqual(data["mode"], "basic")
        self.assertTrue(any(c["specialty"] == "Dentistry" for c in data["cards"]))

    def test_emergency_never_goes_to_ai(self):
        with mock.patch("assistant.llm.requests.post") as post:
            data = chat(self.client, "my father can't breathe")
        post.assert_not_called()
        self.assertTrue(data["urgent"])
