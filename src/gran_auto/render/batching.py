from __future__ import annotations

from dataclasses import dataclass
from math import ceil
from typing import Generic, Sequence, TypeVar

T = TypeVar("T")


@dataclass(frozen=True)
class BatchGroup(Generic[T]):
    group_index: int
    members: list[T]


def balance_groups(items: Sequence[T], max_per_group: int = 10) -> list[BatchGroup[T]]:
    """Reparte `items` en el menor numero de grupos posible de forma equitativa.

    K = ceil(N / max_per_group); los tamanos de grupo difieren como maximo en 1
    miembro (ej. N=14, max=10 -> [7, 7], nunca [10, 4]; N=23, max=10 -> [8, 8, 7]).
    El orden de `items` se preserva; ordenar antes de llamar es responsabilidad
    del caller.
    """
    n = len(items)
    if n == 0:
        return []
    if max_per_group < 1:
        raise ValueError("max_per_group debe ser >= 1")

    k = ceil(n / max_per_group)
    base, remainder = divmod(n, k)
    sizes = [base + 1] * remainder + [base] * (k - remainder)

    groups: list[BatchGroup[T]] = []
    cursor = 0
    for group_index, size in enumerate(sizes):
        groups.append(BatchGroup(group_index=group_index, members=list(items[cursor:cursor + size])))
        cursor += size
    return groups
