"""Controlled failure and recovery of the lend write (brief section 5).

Test double: the audit write that Order.save() makes in the SAME transaction as the loan
(order.models.record) is made to fail, as if the audit store became unavailable after the
loan row was inserted. The test then checks the persisted state, restores the dependency,
retries, and checks the final state, including a repeated request (no duplicate loan).

Run inside the app container (it uses its own test database, not the app's data):
  docker compose cp tests/team/perf/test_recovery.py web:/app/library/order/test_team_recovery.py
  docker compose exec -T web python manage.py test order.test_team_recovery -v 2
  docker compose exec -T web rm /app/library/order/test_team_recovery.py
"""
from unittest import mock

from django.apps import apps
from django.db import OperationalError
from django.test import TransactionTestCase
from django.urls import reverse

from authentication.models import ROLE_LIBRARIAN, ROLE_VISITOR, CustomUser
from book.models import Book
from order.models import Order


def make_user(email, role, last_name):
    return CustomUser.objects.create_user(
        email=email,
        password="recover123password",
        first_name="Test",
        middle_name="Recovery",
        last_name=last_name,
        role=role,
        is_active=True,
    )


def audit_rows():
    """Every row in the audit app, whatever its models are called."""
    return sum(m.objects.count() for m in apps.get_app_config("audit").get_models())


class LendRecoveryTest(TransactionTestCase):
    def setUp(self):
        self.librarian = make_user("rec.librarian@library.com", ROLE_LIBRARIAN, "Librarian")
        self.reader = make_user("rec.reader@library.com", ROLE_VISITOR, "Reader")
        self.book = Book.objects.create(name="Recovery Book", description="Synthetic.", count=3)
        self.client.force_login(self.librarian)
        self.client.raise_request_exception = False  # a crash must come back as a 500
        self.url = reverse("order_lend")
        self.form = {"reader": self.reader.pk, "book": self.book.pk, "days": 14}

    def state(self):
        book = Book.objects.get(pk=self.book.pk)
        return {
            "loans": Order.objects.filter(book=self.book).count(),
            "available": book.available_count,
            "audit": audit_rows(),
        }

    def test_failed_lend_leaves_nothing_and_retry_creates_exactly_one_loan(self):
        start = self.state()
        self.assertEqual(start["loans"], 0)
        self.assertEqual(start["available"], 3)

        # 1. The dependency fails after the loan row is written.
        with mock.patch(
            "order.models.record", side_effect=OperationalError("audit store unavailable")
        ) as down:
            response = self.client.post(self.url, self.form)
        self.assertEqual(response.status_code, 500)
        self.assertEqual(down.call_count, 1)  # the failure really hit the write
        # 2. Persisted state: everything rolled back, nothing half-written.
        self.assertEqual(self.state(), start)

        # 3. Dependency restored: the same request is retried and succeeds.
        response = self.client.post(self.url, self.form)
        self.assertEqual(response.status_code, 302)
        after_retry = self.state()
        self.assertEqual(after_retry["loans"], 1)
        self.assertEqual(after_retry["available"], start["available"] - 1)
        self.assertGreater(after_retry["audit"], start["audit"])

        # 4. Repeating the request creates no duplicate: it is refused, nothing changes.
        response = self.client.post(self.url, self.form)
        self.assertEqual(response.status_code, 200)  # the form shown again with the refusal
        self.assertEqual(self.state(), after_retry)
