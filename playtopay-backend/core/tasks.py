import random
from celery import shared_task
from django.db import transaction
from django.utils import timezone
from django.utils import timezone
from datetime import timedelta
from .models import Payout, BalanceHold, LedgerEntry


MAX_RETRIES = 3


@shared_task(bind=True)
def process_payout(self, payout_id):
    with transaction.atomic():

        payout = Payout.objects.select_for_update().get(id=payout_id)

        # ❌ already finished
        if payout.status in ["success", "failed"]:
            return

        # 🔁 retry limit reached
        if payout.retry_count >= MAX_RETRIES:
            hold = BalanceHold.objects.select_for_update().filter(payout=payout).first()

            payout.transition("failed")

            if hold:
                hold.delete()

            payout.save(update_fields=["status"])
            return

        # ✅ mark attempt
        payout.retry_count += 1
        payout.last_attempt_at = timezone.now()
        payout.transition("processing")

        hold = BalanceHold.objects.select_for_update().filter(payout=payout).first()
        if not hold:
            return

        r = random.random()

        if r < 0.7:
            # ✅ SUCCESS
            payout.transition("success")

            LedgerEntry.objects.create(
                merchant=payout.merchant,
                type="debit",
                amount_paise=payout.amount_paise,
                reference_type="payout",
                reference_id=payout.id
            )

            hold.delete()

        elif r < 0.9:
            # ❌ FAILURE → retry later
            payout.save(update_fields=["retry_count", "last_attempt_at"])
            raise self.retry(countdown=2 ** payout.retry_count)

        else:
            # ⏳ STUCK → retry later
            payout.save(update_fields=["retry_count", "last_attempt_at"])
            raise self.retry(countdown=2 ** payout.retry_count)
        
@shared_task
def retry_stuck_payouts():
    threshold = timezone.now() - timedelta(seconds=30)

    stuck_payouts = Payout.objects.filter(
        status="processing",
        last_attempt_at__lt=threshold,
        retry_count__lt=MAX_RETRIES
    )

    for payout in stuck_payouts:
        process_payout.delay(str(payout.id))