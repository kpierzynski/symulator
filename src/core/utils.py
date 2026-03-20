from math import sqrt


def fuzzy_similarity(vec1, vec2):
    """
    Fuzzy / metric similarity in [0,1]
    """

    assert len(vec1) == len(vec2)

    dist = sqrt(sum((x1 - x2) ** 2 for x1, x2 in zip(vec1, vec2)))
    return 1 - dist / len(vec1)
