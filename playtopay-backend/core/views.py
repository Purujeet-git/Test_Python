from django.shortcuts import render
from django.db import transaction
from django.db.models import Sum
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.utils import timezone
from datetime import timedelta
from django.db import IntegrityError

from .models import Merchant, LedgerEntry, Payout, BalanceHold
from .serializers import PayoutSerializer
from .tasks import process_payout

def is_key_valid(payout):
    return payout.idempotency_created_at >= timezone.now() - timedelta(hours=24)


@api_view(["POST"])
def create_payout(request):
    merchant_id = request.data.get("merchant_id")
    amount = request.data.get("amount_paise")
    idempotency_key = request.headers.get("Idempotency-Key")

    try:
        amount = int(amount)
    except:
        return Response({"error": "Invalid amount"}, status=400)
    # ✅ Validate input
    if not merchant_id or not amount:
        return Response({"error": "merchant_id and amount required"}, status=400)

    if not idempotency_key:
        return Response({"error": "Idempotency-Key required"}, status=400)

    # ✅ Safe merchant fetch
    merchant = Merchant.objects.filter(id=merchant_id).first()
    if not merchant:
        return Response({"error": "Merchant not found"}, status=404)
    
    
    with transaction.atomic():

    # 🔒 Lock merchant row
        merchant = Merchant.objects.select_for_update().get(id=merchant_id)

        # ✅ Idempotency check
        LedgerEntry.objects.select_for_update().filter(merchant=merchant)
        BalanceHold.objects.select_for_update().filter(merchant=merchant)
        
        existing = Payout.objects.select_for_update().filter(
            merchant=merchant,
            idempotency_key=idempotency_key
            ).first()
        if existing:
            if is_key_valid(existing):
                return Response(PayoutSerializer(existing).data)
            else:
                existing.delete()
        # ✅ Calculate balances (DB-level)
        total_balance = merchant.get_balance()
        held_balance = merchant.get_held_balance()
        available_balance = total_balance - held_balance

        if available_balance < amount:
            return Response({"error": "Insufficient balance"}, status=400)

        # ✅ Create payout
        try:
            payout = Payout.objects.create(
                merchant=merchant,
                amount_paise=amount,
                idempotency_key=idempotency_key
            )
        except IntegrityError:
            existing = Payout.objects.get(
                merchant=merchant,
                idempotency_key=idempotency_key
            )
            return Response(PayoutSerializer(existing).data)

        # ✅ Hold funds
        BalanceHold.objects.create(
            merchant=merchant,
            amount_paise=amount,
            payout=payout
        )    
    process_payout(str(payout.id))
            
    return Response(PayoutSerializer(payout).data)

@api_view(["GET"])
def get_balance(request,merchant_id):
    merchant = Merchant.objects.filter(id=merchant_id).first()
    if not merchant:
        return Response({"error":"Merchant not found"},status=404)
    
    return Response({
        "total_balance":merchant.get_balance(),
        "held_balance":merchant.get_held_balance(),
        "available_balance":merchant.get_available_balance()
    })
    
@api_view(["GET"])
def get_payouts(request,merchant_id):
    payouts = Payout.objects.filter(merchant_id=merchant_id).order_by("-created_at")
    return Response(PayoutSerializer(payouts,many=True).data)

