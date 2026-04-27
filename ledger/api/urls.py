from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from ledger.api.views import (
    AccountDetailView, AccountListCreateView, BalanceView, DepositView,
    TransactionListView, WithdrawalView,
)

urlpatterns = [
    path("schema", SpectacularAPIView.as_view(), name="schema"),
    path("schema/swagger-ui", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("accounts", AccountListCreateView.as_view(), name="account-list-create"),
    path("accounts/<uuid:account_id>", AccountDetailView.as_view(), name="account-detail"),
    path("accounts/<uuid:account_id>/balance", BalanceView.as_view(), name="account-balance"),
    path("accounts/<uuid:account_id>/deposits", DepositView.as_view(), name="account-deposits"),
    path("accounts/<uuid:account_id>/withdrawals", WithdrawalView.as_view(), name="account-withdrawals"),
    path("accounts/<uuid:account_id>/transactions", TransactionListView.as_view(), name="account-transactions"),
]
