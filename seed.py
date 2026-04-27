import uuid
from core.models import Merchant, LedgerEntry

m1 = Merchant.objects.create(name="Alice")

LedgerEntry.objects.create(
    merchant=m1,
    type="credit",
    amount_paise=500000,
    reference_type="seed",
    reference_id=uuid.uuid4()
)

print("Seeded!")