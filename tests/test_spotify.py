import pytest

pytest.importorskip("requests")

from spotify import batched


def test_batched_returns_full_and_partial_batches():
    assert list(batched(range(8), 3)) == [
        [0, 1, 2],
        [3, 4, 5],
        [6, 7],
    ]


def test_batched_handles_empty_input():
    assert list(batched([], 3)) == []


@pytest.mark.parametrize("size", [0, -1])
def test_batched_rejects_non_positive_batch_size(size):
    with pytest.raises(ValueError):
        list(batched([1, 2, 3], size))
