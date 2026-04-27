from django.db import models
from django.db.models import Sum, Case, When, F, BigIntegerField
import uuid
from django.db.models import Q
class Merchant(models.Model):
    name = models.CharField(max_length=255)

    def __str__(self):
        return self.name

    def get_balance(self):
        result = self.ledger_entries.aggregate(
            balance=Sum(
                Case(
                    When(type="credit", then=F("amount_paise")),
                    When(type="debit", then=-F("amount_paise")),
                    output_field=BigIntegerField(),
                )
            )
        )
        return result["balance"] or 0

    def get_held_balance(self):
        return self.balancehold_set.aggregate(
            total=Sum("amount_paise")
        )["total"] or 0

    def get_available_balance(self):
        return self.get_balance() - self.get_held_balance()

    def verify_ledger_integrity(self):
        credits = self.ledger_entries.filter(type="credit").aggregate(
            total=Sum("amount_paise")
        )["total"] or 0

        debits = self.ledger_entries.filter(type="debit").aggregate(
            total=Sum("amount_paise")
        )["total"] or 0

        return credits - debits


class LedgerEntry(models.Model):
    CREDIT = "credit"
    DEBIT = "debit"

    TYPE_CHOICES = [
        (CREDIT, "Credit"),
        (DEBIT, "Debit"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    merchant = models.ForeignKey(
        Merchant,
        on_delete=models.CASCADE,
        related_name="ledger_entries"  # 👈 matches your get_balance()
    )

    type = models.CharField(max_length=10, choices=TYPE_CHOICES)

    amount_paise = models.BigIntegerField()

    reference_type = models.CharField(max_length=50)
    reference_id = models.UUIDField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["merchant","type"]),
        ]
        constraints = [
            models.CheckConstraint(
                check=Q(amount_paise__gte=0),
                name="amount_non_negative"
            )
        ]

    def __str__(self):
        return f"{self.merchant.name} - {self.type} - {self.amount_paise}"
    
class Payout(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("processing", "Processing"),
        ("success", "Success"),
        ("failed", "Failed"),
    ]
    VALID_TRANSITIONS = {
        "pending":["processing"],
        "processing":["success","failed"],
        "success":[],
        "failed":[],
    }
    
    def can_transition(self,new_state):
        return new_state in self.VALID_TRANSITIONS[self.status]
    
    retry_count = models.IntegerField(default=0)
    last_attempt_at = models.DateTimeField(null=True,blank=True)
    def transition(self,new_state):
        if not self.can_transition(new_state):
            raise ValueError(f"Invalid transition: {self.status} -> {new_state}")
        
        self.status = new_state
        self.save(update_fields=["status"])

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE)

    amount_paise = models.BigIntegerField()

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")

    idempotency_key = models.CharField(max_length=255)
    idempotency_created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["merchant", "idempotency_key"],
                name="unique_idempotency_per_merchant"
            )
        ]
        indexes = [
            models.Index(fields=["merchant","created_at"]),
        ]

    created_at = models.DateTimeField(auto_now_add=True)
    
class BalanceHold(models.Model):
    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE)

    amount_paise = models.BigIntegerField()

    payout = models.OneToOneField(Payout, on_delete=models.CASCADE)

    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        indexes = [
            models.Index(fields=["merchant"]),
        ]