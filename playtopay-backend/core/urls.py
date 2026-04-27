from  django.urls import path
from .views import create_payout,get_balance,get_payouts

urlpatterns = [
    path("payouts",create_payout),
    path("balance/<int:merchant_id>",get_balance),
    path("payouts/<int:merchant_id>",get_payouts),
]