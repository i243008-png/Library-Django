"""Team mutation operators based on the library's business rules (Area 1, Hafsa)."""
import parso.python.tree as pt
from cosmic_ray.operators.operator import Example, Operator

LOOKUP_SWAP = {"__lt": "__lte", "__lte": "__lt", "__gt": "__gte", "__gte": "__gt"}
REFUSAL_CODES = [
    "overdue_loan",
    "already_on_loan",
    "already_reserved",
    "reservation_limit",
    "no_copy_available",
]


class OrmLookupBoundary(Operator):
    """Swap a Django lookup boundary: __lt <-> __lte and __gt <-> __gte.
    Targets the due-date rule (BR3): plated_end_at__lt=now means strictly before now."""

    def _suffix(self, node):
        if isinstance(node, pt.Name):
            for suffix in ("__lte", "__gte", "__lt", "__gt"):
                if node.value.endswith(suffix):
                    return suffix
        return None

    def mutation_positions(self, node):
        if self._suffix(node):
            yield (node.start_pos, node.end_pos)

    def mutate(self, node, index):
        suffix = self._suffix(node)
        node.value = node.value[: -len(suffix)] + LOOKUP_SWAP[suffix]
        return node

    @classmethod
    def examples(cls):
        return (Example("f(a__lt=1)", "f(a__lte=1)"),)


class RefusalCodeSwap(Operator):
    """Replace one refusal code with the next one (BR2, BR3, BR5 refusals)."""

    def _code(self, node):
        if isinstance(node, pt.String):
            text = node.value
            if len(text) >= 3 and text[0] in "\"'" and text[-1] == text[0]:
                if text[1:-1] in REFUSAL_CODES:
                    return text[1:-1]
        return None

    def mutation_positions(self, node):
        if self._code(node):
            yield (node.start_pos, node.end_pos)

    def mutate(self, node, index):
        code = self._code(node)
        nxt = REFUSAL_CODES[(REFUSAL_CODES.index(code) + 1) % len(REFUSAL_CODES)]
        quote = node.value[0]
        node.value = f"{quote}{nxt}{quote}"
        return node

    @classmethod
    def examples(cls):
        return (Example('x = "overdue_loan"', 'x = "already_on_loan"'),)


class Provider:
    _OPS = {op.__name__: op for op in (OrmLookupBoundary, RefusalCodeSwap)}

    def __iter__(self):
        return iter(self._OPS)

    def __getitem__(self, name):
        return self._OPS[name]
