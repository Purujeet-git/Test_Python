# EXPLAINER

## 1. The Ledger

**Query:**

```python
result = self.ledger_entries.aggregate(
    balance=Sum(
        Case(
            When(type="credit", then=F("amount_paise")),
            When(type="debit", then=-F("amount_paise")),
            output_field=BigIntegerField(),
        )
    )
)
```

**Why:**
Balances are derived from ledger entries instead of stored.
This prevents drift and ensures financial correctness.

---

## 2. The Lock

**Code:**

```python
with transaction.atomic():
    merchant = Merchant.objects.select_for_update().get(id=merchant_id)

    LedgerEntry.objects.select_for_update().filter(merchant=merchant)
    BalanceHold.objects.select_for_update().filter(merchant=merchant)
```

**Explanation:**
Uses PostgreSQL row-level locking (`SELECT FOR UPDATE`) to prevent race conditions.
Only one transaction can modify balance-related rows at a time.

---

## 3. The Idempotency

**Mechanism:**

```python
existing = Payout.objects.filter(
    merchant=merchant,
    idempotency_key=idempotency_key
).first()
```

**If duplicate request arrives:**

* If first request completed → return same response
* If first is in-flight → DB unique constraint prevents duplicate

Handled via:

```python
except IntegrityError:
    return existing payout
```

---

## 4. The State Machine

**Check:**

```python
def transition(self, new_state):
    if new_state not in VALID_TRANSITIONS[self.status]:
        raise ValueError("Invalid transition")
```

**Why:**
Prevents illegal transitions like:

* failed → success
* success → pending

---

## 5. The AI Audit

**AI Suggested (WRONG):**

```python
total_credit = sum(entry.amount for entry in entries)
```

❌ Problem:

* Done in Python
* Race conditions possible
* Not atomic

**Fixed:**

```python
Sum(Case(...))
```

✔ DB-level aggregation
✔ Atomic
✔ Consistent

---
