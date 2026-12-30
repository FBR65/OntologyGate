"""Eigenschaftstests (SPEC §14): Term-Hash, Beleg-Hash, Zahlennormalform."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st
from toolgatehouse.core import canonical_json, sha256_text
from toolgatehouse.terms import term_hash

from ontologygate.antwort import normalform

WORT = st.text(alphabet=st.characters(min_codepoint=97, max_codepoint=122), min_size=1, max_size=30)


@given(WORT, WORT, WORT)
def test_term_hash_gleich_fuer_gleiche_eingabe(a: str, b: str, c: str) -> None:
    assert term_hash("t", a, b, c) == term_hash("t", a, b, c)
    assert len(term_hash("t", a, b, c)) == 64


@given(WORT, WORT, WORT, WORT)
def test_term_hash_aendert_sich_mit_jedem_feld(a: str, b: str, c: str, d: str) -> None:
    basis = term_hash("t", a, b, c)
    assert term_hash("t", a + d, b, c) != basis
    assert term_hash("t", a, b + d, c) != basis
    assert term_hash("t", a, b, c + d) != basis


@given(st.lists(st.dictionaries(WORT, st.integers(-10**6, 10**6), max_size=4), max_size=6))
def test_beleg_hash_passt_zum_detail(belege: list[dict[str, int]]) -> None:
    detail = canonical_json(belege)
    assert sha256_text(detail) == sha256_text(canonical_json(belege))
    assert canonical_json(belege) == canonical_json(belege)


@given(st.integers(min_value=0, max_value=10**9))
def test_normalform_ist_idempotent(wert: int) -> None:
    text = str(wert)
    normal = normalform(text)
    assert normal is not None
    assert normalform(normal) == normal


@given(st.integers(min_value=1000, max_value=10**9), st.integers(min_value=0, max_value=99))
def test_deutsche_schreibweise_mit_punkt_und_komma(ganz: int, nachkomma: int) -> None:
    tausender = f"{ganz:,}".replace(",", ".")
    deutsch = f"{tausender},{nachkomma:02d}"
    normal = normalform(deutsch)
    assert normal == f"{ganz}.{nachkomma:02d}"
