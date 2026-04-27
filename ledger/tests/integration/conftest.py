import pytest
from rest_framework.test import APIClient


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def external_id():
    from django.conf import settings
    import uuid
    return uuid.UUID(settings.EXTERNAL_ACCOUNT_ID)
