
"""Performance test seed.

Creates fresh books and readers on every execution.
Each VU receives one book and its own pool of readers.

Prints:
PERF_JSON {"books": [...], "readers": [[...], ...]}
"""

import json
import uuid

from django.test.utils import override_settings

from authentication.models import ROLE_VISITOR, CustomUser
from book.models import Book


USERS = 5
READERS_PER_USER = 150
COPIES = 1000

# A new identifier on every seed execution.
# This prevents previous smoke-test data from being reused.
RUN_ID = uuid.uuid4().hex[:12]

books = []
readers = []

with override_settings(
    PASSWORD_HASHERS=[
        "django.contrib.auth.hashers.MD5PasswordHasher"
    ]
):
    for u in range(1, USERS + 1):

        # Create a completely fresh book for this test run.
        book = Book.objects.create(
            name=f"PERF {RUN_ID} Book {u}",
            description="Synthetic book for performance testing.",
            count=COPIES,
        )

        books.append(book.pk)

        reader_block = []

        for i in range(1, READERS_PER_USER + 1):

            email = (
                f"perf.{RUN_ID}.u{u}.r{i}@library.com"
            )

            user = CustomUser.objects.create_user(
                email=email,
                password="perf123password",
                first_name="Perf",
                middle_name="Test",
                last_name=f"U{u}R{i}",
                role=ROLE_VISITOR,
                is_active=True,
            )

            reader_block.append(user.pk)

        readers.append(reader_block)


print(
    "PERF_JSON "
    + json.dumps({
        "books": books,
        "readers": readers,
    })
)
