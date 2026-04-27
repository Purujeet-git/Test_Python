import threading
from django.test import TestCase
from rest_framework.test import APIClient
from core.models import Merchant, LedgerEntry


class ConcurrencyTest(TestCase):

    def setUp(self):
        self.client = APIClient()

        # Create merchant
        self.merchant = Merchant.objects.create(name="Test")

        # Add ₹100 (10000 paise)
        LedgerEntry.objects.create(
            merchant=self.merchant,
            type="credit",
            amount_paise=10000,
            reference_type="test",
            reference_id="11111111-1111-1111-1111-111111111111"
        )

    def make_request(self, results, index):
        response = self.client.post(
            "/api/v1/payouts",
            {
                "merchant_id": self.merchant.id,
                "amount_paise": 6000
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY=f"key-{index}"
        )
        results[index] = response

    def test_concurrent_payouts(self):
        results = {}

        t1 = threading.Thread(target=self.make_request, args=(results, 1))
        t2 = threading.Thread(target=self.make_request, args=(results, 2))

        t1.start()
        t2.start()

        t1.join()
        t2.join()

        responses = list(results.values())

        success_count = sum(
            1 for r in responses if r.status_code == 200
        )

        failure_count = sum(
            1 for r in responses if r.status_code == 400
        )

        # ✅ Only one should succeed
        self.assertEqual(success_count, 1)
        self.assertEqual(failure_count, 1)