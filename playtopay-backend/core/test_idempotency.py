from django.test import TestCase
from rest_framework.test import APIClient
from core.models import Merchant, LedgerEntry, Payout


class IdempotencyTest(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.merchant = Merchant.objects.create(name="Test")

        LedgerEntry.objects.create(
            merchant=self.merchant,
            type="credit",
            amount_paise=10000,
            reference_type="test",
            reference_id="22222222-2222-2222-2222-222222222222"
        )

    def test_idempotent_payout(self):
        key = "same-key"

        # First request
        res1 = self.client.post(
            "/api/v1/payouts",
            {
                "merchant_id": self.merchant.id,
                "amount_paise": 5000
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY=key
        )

        # Second request (same key)
        res2 = self.client.post(
            "/api/v1/payouts",
            {
                "merchant_id": self.merchant.id,
                "amount_paise": 5000
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY=key
        )

        self.assertEqual(res1.status_code, 200)
        self.assertEqual(res2.status_code, 200)

        # ✅ Same payout ID
        self.assertEqual(res1.data["id"], res2.data["id"])

        # ✅ Only one payout exists
        self.assertEqual(Payout.objects.count(), 1)