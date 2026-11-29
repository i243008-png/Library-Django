"""Tests written to kill surviving mutants (Area 1, Hafsa).

Each test names the surviving mutants it targets (Cosmic Ray operator and
occurrence number, as printed by cr-report). Audit calls are captured by
patching order.models.record, so the tests do not depend on how the audit
table is stored.

Mutants judged equivalent (no test can kill them) are listed in the
mutation analysis table in the report, not here:
  services  Mul_Div 1            check() signature marker * becomes /
  services  LtE_Eq 0             available_count is max(0, ...), never negative
  models    LtE_Eq 0             same reason
  models    ReplaceOrWithAnd 0   one database, using or router == using and router
"""

from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from authentication.models import ROLE_LIBRARIAN, CustomUser
from book.models import Book
from book.testing import FakeEncoderMixin
from order.models import BookUnavailableError, Order, Reservation, as_text
from order.services import RESERVATION_LIMIT, ReservationRefused, lend, reserve


def make_user(email, pk=None, role=0):
    extra = {"id": pk} if pk is not None else {}
    return CustomUser.objects.create_user(
        email=email,
        password="test-password",
        first_name="Test",
        middle_name="",
        last_name="User",
        is_active=True,
        role=role,
        **extra,
    )


def names(rec):
    """The audit event names recorded, in order."""
    return [call.args[0] for call in rec.call_args_list]


def args_of(rec, name):
    """The positional arguments of the one audit call called `name`."""
    found = [call.args for call in rec.call_args_list if call.args[0] == name]
    assert len(found) == 1, f"expected one {name} event, got {names(rec)}"
    return found[0]


class LoanBase(FakeEncoderMixin, TestCase):
    def setUp(self):
        self.now = timezone.now()
        self.due = self.now + timedelta(days=7)
        self.u1 = make_user("kill1@example.com")
        self.u2 = make_user("kill2@example.com")
        self.single = Book.objects.create(name="Single copy", count=1)  # lower id
        self.other_book = Book.objects.create(name="Other book", count=1)  # higher id

    def hold(self, user, book):
        return Order.objects.create(user=user, book=book, plated_end_at=self.due)

    def returned(self, user, book):
        return Order.objects.create(
            user=user, book=book, plated_end_at=self.due, end_at=self.now
        )


class PartialSaveUserFieldTests(LoanBase):
    """Order.save(update_fields=...) and the user of the loan (models line 136)."""

    def test_a_partial_save_without_user_ignores_an_in_memory_reader_change(self):
        # Kills: BitAnd_Sub 3, BitAnd_BitOr 3, BitAnd_BitXor 3
        loan = self.hold(self.u1, self.single)
        loan.user = self.u2
        with patch("order.models.record") as rec:
            loan.save(update_fields=["plated_end_at"])
        self.assertEqual(names(rec), [])
        self.assertEqual(Order.objects.get(pk=loan.pk).user_id, self.u1.pk)

    def test_a_partial_save_with_user_records_the_reassignment(self):
        # Kills: Delete_Not 2, AddNot 11
        loan = self.hold(self.u1, self.single)
        loan.user = self.u2
        with patch("order.models.record") as rec:
            loan.save(update_fields=["user"])
        self.assertEqual(names(rec), ["loan_reassigned"])
        args = args_of(rec, "loan_reassigned")
        self.assertEqual(args[4], {"user": self.u1.pk})
        self.assertEqual(args[5], {"user": self.u2.pk})
        self.assertEqual(Order.objects.get(pk=loan.pk).user_id, self.u2.pk)


class ReassignmentAuditTests(LoanBase):
    """The 'moved' audit entry (models line 185)."""

    def test_moving_to_a_book_with_a_higher_id_records_only_the_book(self):
        # Kills: NotEq_Eq 1, NotEq_Gt 1, NotEq_GtE 1, NotEq_LtE 1, NotEq_Is 1,
        #        AddNot 18
        loan = self.hold(self.u1, self.single)
        self.assertLess(self.single.pk, self.other_book.pk)
        loan.book = self.other_book
        with patch("order.models.record") as rec:
            loan.save()
        self.assertEqual(names(rec), ["loan_reassigned"])
        args = args_of(rec, "loan_reassigned")
        self.assertEqual(args[4], {"book": self.single.pk})
        self.assertEqual(args[5], {"book": self.other_book.pk})

    def test_moving_to_a_book_with_a_lower_id_records_only_the_book(self):
        # Kills: NotEq_Lt 1 (and the other comparison variants again)
        loan = self.hold(self.u1, self.other_book)
        loan.book = self.single
        with patch("order.models.record") as rec:
            loan.save()
        self.assertEqual(names(rec), ["loan_reassigned"])
        args = args_of(rec, "loan_reassigned")
        self.assertEqual(args[4], {"book": self.other_book.pk})
        self.assertEqual(args[5], {"book": self.single.pk})

    def test_a_save_that_moves_nothing_records_no_reassignment(self):
        # Kills: AddNot 18
        loan = self.hold(self.u1, self.single)
        loan.plated_end_at = self.due + timedelta(days=1)
        with patch("order.models.record") as rec:
            loan.save()
        self.assertEqual(names(rec), [])


class ReassignmentAuditLargeIdTests(FakeEncoderMixin, TestCase):
    """Ids above 256 are separate int objects in CPython, which is what tells
    `!=` from `is not`. Kills: NotEq_IsNot 1. If this class errors while making
    the users or books, tell me the message instead of changing the test."""

    def test_unchanged_reader_is_not_reported_as_moved_for_large_ids(self):
        reader = make_user("large@example.com", pk=100001)
        first = Book.objects.create(pk=100001, name="Large one", count=1)
        second = Book.objects.create(pk=100002, name="Large two", count=1)
        due = timezone.now() + timedelta(days=7)
        loan = Order.objects.create(user=reader, book=first, plated_end_at=due)
        loan.book = second
        with patch("order.models.record") as rec:
            loan.save()
        args = args_of(rec, "loan_reassigned")
        self.assertEqual(args[4], {"book": 100001})
        self.assertEqual(args[5], {"book": 100002})


class ReturnAndReopenAuditTests(LoanBase):
    """Which audit event a save records (models lines 176 to 181)."""

    def test_returning_an_open_loan_records_loan_returned(self):
        # Kills: IsNot_Is 5, Is_IsNot 6, AddNot 17
        loan = self.hold(self.u1, self.single)
        loan.end_at = self.now
        with patch("order.models.record") as rec:
            loan.save()
        self.assertEqual(names(rec), ["loan_returned"])
        args = args_of(rec, "loan_returned")
        self.assertEqual(args[4], {"end_at": None})
        self.assertEqual(args[5], {"end_at": as_text(self.now)})

    def test_reopening_a_returned_loan_records_loan_reopened(self):
        # Kills: Is_IsNot 7, IsNot_Is 6
        loan = self.returned(self.u1, self.single)
        loan.end_at = None
        with patch("order.models.record") as rec:
            loan.save()
        self.assertEqual(names(rec), ["loan_reopened"])
        args = args_of(rec, "loan_reopened")
        self.assertEqual(args[4], {"end_at": as_text(self.now)})
        self.assertEqual(args[5], {"end_at": None})

    def test_changing_the_return_time_of_a_closed_loan_records_nothing(self):
        # Kills: Is_IsNot 6, AddNot 17, AndWithOr 4
        loan = self.returned(self.u1, self.single)
        loan.end_at = self.now + timedelta(hours=1)
        with patch("order.models.record") as rec:
            loan.save()
        self.assertEqual(names(rec), [])

    def test_changing_the_due_date_of_an_open_loan_records_nothing(self):
        # Kills: AndWithOr 3, AndWithOr 4
        loan = self.hold(self.u1, self.single)
        loan.plated_end_at = self.due + timedelta(days=1)
        with patch("order.models.record") as rec:
            loan.save()
        self.assertEqual(names(rec), [])


class CopyRuleDirectionTests(LoanBase):
    def test_moving_to_a_lower_id_book_with_no_free_copy_is_refused(self):
        # Kills: NotEq_Lt 0 (the existing test only moves to a higher id)
        loan = self.hold(self.u1, self.other_book)
        self.hold(self.u2, self.single)  # the only copy of `single` is out
        loan.book = self.single
        with self.assertRaises(BookUnavailableError):
            loan.save()
        self.assertEqual(Order.objects.get(pk=loan.pk).book_id, self.other_book.pk)


class StaticHelperViaInstanceTests(LoanBase):
    """The helpers are staticmethods, so they also work on an instance.
    Kills: RemoveDecorator 0, 1, 2, 3, 4."""

    def test_create_through_an_instance(self):
        loan = self.hold(self.u1, self.single)
        created = loan.create(self.u2, self.other_book, self.due)
        self.assertIsInstance(created, Order)

    def test_get_by_id_through_an_instance(self):
        loan = self.hold(self.u1, self.single)
        self.assertEqual(loan.get_by_id(loan.pk), loan)

    def test_get_all_through_an_instance(self):
        loan = self.hold(self.u1, self.single)
        self.assertIn(loan, loan.get_all())

    def test_get_not_returned_books_through_an_instance(self):
        loan = self.hold(self.u1, self.single)
        self.assertEqual(len(list(loan.get_not_returned_books())), 1)

    def test_delete_by_id_through_an_instance(self):
        loan = self.hold(self.u1, self.single)
        loan.delete_by_id(loan.pk)
        self.assertFalse(Order.objects.filter(pk=loan.pk).exists())


class ReservationServiceKillTests(FakeEncoderMixin, TestCase):
    """check(reserving=True) through reserve() (services lines 145 to 151)."""

    def setUp(self):
        self.now = timezone.now()
        self.reader = make_user("res1@example.com")
        self.other = make_user("res2@example.com")

    def test_more_active_reservations_than_the_limit_still_refuse(self):
        # Kills: GtE_Eq 0, GtE_Is 0 (the old test stops at exactly the limit)
        for number in range(RESERVATION_LIMIT + 1):
            held = Book.objects.create(name=f"Held {number}", count=1)
            Reservation.objects.create(
                user=self.reader,
                book=held,
                expires_at=self.now + timedelta(hours=1),
            )
        extra = Book.objects.create(name="One more", count=1)
        with self.assertRaises(ReservationRefused) as caught:
            reserve(self.reader, extra, now=self.now)
        self.assertEqual(caught.exception.code, "reservation_limit")

    def test_the_reader_text_is_used_when_check_gets_no_librarian_flag(self):
        # Kills: services ReplaceFalseWithTrue 1 (default librarian=False)
        book = Book.objects.create(name="Taken", count=1)
        Order.objects.create(
            user=self.other, book=book, plated_end_at=self.now + timedelta(days=7)
        )
        with self.assertRaises(ReservationRefused) as caught:
            reserve(self.reader, book, now=self.now)
        self.assertEqual(caught.exception.code, "no_copy_available")
        self.assertIn("Try again later", caught.exception.message)
        self.assertNotIn("reservation may be holding", caught.exception.message)


class LibrarianMessageTests(FakeEncoderMixin, TestCase):
    """A librarian who is refused gets the librarian's wording, not the reader's
    (MESSAGES in order/services.py). The old tests check only the refusal code."""

    LIBRARIAN_TEXT = "A reservation may be holding the last one"
    READER_TEXT = "Try again later"

    def setUp(self):
        self.now = timezone.now()
        self.librarian = make_user("lib@example.com", role=ROLE_LIBRARIAN)
        self.reader = make_user("rdr@example.com")
        self.other = make_user("oth@example.com")

    def test_lend_with_no_copy_uses_the_librarian_wording(self):
        # Kills: services ReplaceTrueWithFalse 12 (lend() passes librarian=True)
        book = Book.objects.create(name="Single copy", count=1)
        Order.objects.create(
            user=self.other, book=book, plated_end_at=self.now + timedelta(days=7)
        )
        with self.assertRaises(ReservationRefused) as caught:
            lend(self.librarian, self.reader, book, days=7, now=self.now)
        self.assertEqual(caught.exception.code, "no_copy_available")
        self.assertIn(self.LIBRARIAN_TEXT, caught.exception.message)
        self.assertNotIn(self.READER_TEXT, caught.exception.message)

    def test_a_lost_race_for_the_last_copy_uses_the_librarian_wording(self):
        # Kills: services ReplaceTrueWithFalse 11 (start_loan() refusal)
        book = Book.objects.create(name="Single copy", count=1)
        with patch.object(Order, "save", side_effect=BookUnavailableError("gone")):
            with self.assertRaises(ReservationRefused) as caught:
                lend(self.librarian, self.reader, book, days=7, now=self.now)
        self.assertEqual(caught.exception.code, "no_copy_available")
        self.assertIn(self.LIBRARIAN_TEXT, caught.exception.message)
        self.assertNotIn(self.READER_TEXT, caught.exception.message)
