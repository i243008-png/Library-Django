def check(
    reader, book, now, *, reserving, librarian=False, availability=True, own_loan=None
):
    """The first of R13's rules that refuses, or None. ``own_loan`` is the loan of the
    reservation being issued, which does not count as the book already on loan."""
    name = f"{reader.first_name} {reader.last_name}"
    overdue = (
        Order.objects.filter(user=reader, end_at__isnull=True, plated_end_at__lt=now)
        .select_related("book")
        .order_by("plated_end_at")
        .first()
    )
    if overdue is not None:
        return refusal(
            "overdue_loan",
            librarian=librarian,
            book=overdue.book.name,
            due=local(overdue.plated_end_at, DATE),
            reader=name,
            context={
                "book": overdue.book_id,
                "due": timezone.localtime(overdue.plated_end_at).isoformat(),
            },
        )
    on_loan = Order.objects.filter(user=reader, book=book, end_at__isnull=True)
    if on_loan.exclude(pk=own_loan).exists():
        return refusal(
            "already_on_loan", librarian=librarian, book=book.name, reader=name
        )
    if reserving:
        held = active_reservations(reader, now).filter(book=book).first()
        if held is not None:
            return refusal(
                "already_reserved", book=book.name, deadline=local(held.expires_at)
            )
        if active_reservations(reader, now).count() >= RESERVATION_LIMIT:
            return refusal("reservation_limit")
    if availability:
        available = Book.objects.with_availability(now).get(pk=book.pk)
        if available.available_count <= 0:
            return refusal("no_copy_available", librarian=librarian, book=book.name)
    return None
