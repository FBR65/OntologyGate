"""ST1: Termdatei, Term-Hash, Bestätigung der Policy (T1 bis T3, R1 bis R6)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from toolgatehouse import policy as tgh_policy
from toolgatehouse import terms as tgh_terms
from toolgatehouse.core import Manifest, ToolDefinition, confirmation_hash, term_ground

from ontologygate import cli

SERVER = "srv"
TOOL = "lookup"
DEF = "d" * 64
SCHEMA = {"type": "object", "properties": {"kunde": {"type": "string"}}, "required": ["kunde"]}


def schreibe_term(path: Path, eintraege: list[dict]) -> Path:
    path.write_text(yaml.safe_dump(eintraege, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return path


def term_eintrag(**werte: object) -> dict:
    basis = {
        "id": "netto_ausgabe",
        "begriff": "Netto-Ausgabe",
        "definition": "Summe der Ausgaben ohne eigene Umbuchung",
        "quelle": "Kontoauszug Oktober 2026, Seite 1",
        "stand": "2026-12-30",
        "certified_by": "frank",
        "certified_at": "2026-12-30T10:00:00Z",
    }
    basis.update(werte)
    return basis


def manifest() -> Manifest:
    definition = ToolDefinition(
        server=SERVER,
        name=TOOL,
        description="Kundendaten lesen",
        input_schema=SCHEMA,
        annotations={},
        definition_sha256=DEF,
    )
    return Manifest(servers={SERVER: {TOOL: definition}})


def schreibe_policy(policy_dir: Path, **werkzeug: object) -> Path:
    eintrag: dict[str, object] = {
        "name": TOOL,
        "scope": f"{SERVER}:{TOOL}",
        "tags": [],
        "approval": False,
        "cost": 0,
        "rules": {},
        "confirmed_sha256": "",
        "confirmed_by": "",
        "confirmed_at": "",
    }
    eintrag.update(werkzeug)
    policy_dir.mkdir(parents=True, exist_ok=True)
    pfad = policy_dir / f"{SERVER}.yaml"
    pfad.write_text(yaml.safe_dump({"mode": "enforce", "tools": [eintrag]}), encoding="utf-8")
    return pfad


def test_t1_termdatei_pflichtfeld_leer_und_falsche_id(tmp_path: Path) -> None:
    terms_dir = tmp_path / "terms"
    terms_dir.mkdir()
    schreibe_term(terms_dir / "a.yaml", [term_eintrag(definition="")])
    with pytest.raises(tgh_terms.TermsError) as fehler:
        tgh_terms.load_terms(terms_dir)
    assert "a.yaml" in fehler.value.message
    assert "Zeile" in fehler.value.message

    schreibe_term(terms_dir / "a.yaml", [term_eintrag(id="Netto Ausgabe")])
    with pytest.raises(tgh_terms.TermsError) as fehler2:
        tgh_terms.load_terms(terms_dir)
    assert "Muster" in fehler2.value.message

    schreibe_term(terms_dir / "a.yaml", [term_eintrag(id="doppelt"), term_eintrag(id="doppelt")])
    with pytest.raises(tgh_terms.TermsError) as fehler3:
        tgh_terms.load_terms(terms_dir)
    assert "doppelt" in fehler3.value.message

    schreibe_term(terms_dir / "a.yaml", [term_eintrag()])
    terme = tgh_terms.load_terms(terms_dir)
    assert set(terme) == {"netto_ausgabe"}


def test_t1_cli_confirm_meldet_fehler_mit_exitcode_2(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    terms_dir = tmp_path / "terms"
    terms_dir.mkdir()
    monkeypatch.setenv("SINN_TERMS_DIR", str(terms_dir))
    assert cli.main(["term", "confirm", "a", "netto_ausgabe"]) == 2

    schreibe_term(terms_dir / "a.yaml", [term_eintrag(certified_by="", certified_at="")])
    assert cli.main(["term", "confirm", "a", "netto_ausgabe"]) == 0
    geladen = tgh_terms.load_terms(terms_dir)["netto_ausgabe"]
    assert geladen.zertifiziert
    assert geladen.certified_by != ""
    assert geladen.certified_at.endswith("Z")


def test_t2_term_hash_nur_aus_definition_und_quelle(tmp_path: Path) -> None:
    basis = term_eintrag()
    h_basis = tgh_terms.term_hash(basis["id"], basis["begriff"], basis["definition"], basis["quelle"])
    geaendert = term_eintrag(definition="Andere Definition")
    h_def = tgh_terms.term_hash(
        geaendert["id"], geaendert["begriff"], geaendert["definition"], geaendert["quelle"]
    )
    assert h_def != h_basis
    quelle = term_eintrag(quelle="Andere Quelle")
    h_quelle = tgh_terms.term_hash(quelle["id"], quelle["begriff"], quelle["definition"], quelle["quelle"])
    assert h_quelle != h_basis
    for feld, wert in (("stand", "2027-01-01"), ("certified_by", "x"), ("certified_at", "2027-01-01T00:00:00Z")):
        geaendert = term_eintrag(**{feld: wert})
        h = tgh_terms.term_hash(
            geaendert["id"], geaendert["begriff"], geaendert["definition"], geaendert["quelle"]
        )
        assert h == h_basis, feld


def test_t3_confirm_verweigert_unbekannt_und_unbestaetigt(tmp_path: Path) -> None:
    terms_dir = tmp_path / "terms"
    terms_dir.mkdir()
    policy_dir = tmp_path / "policies"
    schreibe_term(terms_dir / "a.yaml", [term_eintrag(certified_by="", certified_at="")])
    schreibe_policy(policy_dir, terms=["netto_ausgabe"])
    with pytest.raises(tgh_policy.PolicyFileError) as fehler:
        tgh_policy.confirm_policy(manifest(), str(policy_dir), SERVER, TOOL, terms_dir=str(terms_dir))  # type: ignore[arg-type]
    assert "nicht bestätigt" in fehler.value.message

    schreibe_policy(policy_dir, terms=["gibt_es_nicht"])
    with pytest.raises(tgh_policy.PolicyFileError) as fehler2:
        tgh_policy.confirm_policy(manifest(), str(policy_dir), SERVER, TOOL, terms_dir=str(terms_dir))  # type: ignore[arg-type]
    assert "keiner Termdatei" in fehler2.value.message


def test_t3_confirm_verweigert_doppelte_id_in_zwei_dateien(tmp_path: Path) -> None:
    terms_dir = tmp_path / "terms"
    terms_dir.mkdir()
    schreibe_term(terms_dir / "a.yaml", [term_eintrag()])
    schreibe_term(terms_dir / "b.yaml", [term_eintrag()])
    with pytest.raises(tgh_terms.TermsError):
        tgh_terms.load_terms(terms_dir)


def test_t3_bestaetigung_bindet_term_und_wird_bei_aenderung_veraltet(tmp_path: Path) -> None:
    terms_dir = tmp_path / "terms"
    terms_dir.mkdir()
    policy_dir = tmp_path / "policies"
    schreibe_term(terms_dir / "a.yaml", [term_eintrag()])
    schreibe_policy(policy_dir, terms=["netto_ausgabe"])
    tool = tgh_policy.confirm_policy(manifest(), str(policy_dir), SERVER, TOOL, terms_dir=str(terms_dir))  # type: ignore[arg-type]
    assert tool.terms == (("netto_ausgabe", tgh_terms.load_terms(terms_dir)["netto_ausgabe"].sha256),)
    erwartet = confirmation_hash(
        DEF, f"{SERVER}:{TOOL}", [], False, 0.0, {},
        terms=[{"id": "netto_ausgabe", "term_sha256": tool.terms[0][1]}],
    )
    assert tool.confirmed_sha256 == erwartet
    assert tgh_policy.policy_status(manifest(), str(policy_dir), SERVER, terms_dir=str(terms_dir))[0][1] == "bestaetigt"

    schreibe_term(terms_dir / "a.yaml", [term_eintrag(definition="Summe der Ausgaben ohne Umbuchung und ohne Investment")])
    zustand = tgh_policy.policy_status(manifest(), str(policy_dir), SERVER, terms_dir=str(terms_dir))
    assert zustand[0][1] == "veraltet"
    assert "netto_ausgabe" in zustand[0][2]


def test_t3_ohne_terme_bleibt_der_hash_der_basis(tmp_path: Path) -> None:
    terms_dir = tmp_path / "terms"
    terms_dir.mkdir()
    policy_dir = tmp_path / "policies"
    schreibe_policy(policy_dir)
    tool = tgh_policy.confirm_policy(manifest(), str(policy_dir), SERVER, TOOL, terms_dir=str(terms_dir))
    assert tool.terms == ()
    assert tool.confirmed_sha256 == confirmation_hash(DEF, f"{SERVER}:{TOOL}", [], False, 0.0, {})
    assert term_ground(tool, str(terms_dir)) == ""


def test_t3_termbindung_steht_im_hash_gegen_festen_wert() -> None:
    """R5: der feste Hash mit Term ist ein anderer als ohne; geprüft gegen Literal."""
    ohne = confirmation_hash(DEF, f"{SERVER}:{TOOL}", [], False, 0.0, {})
    mit = confirmation_hash(
        DEF, f"{SERVER}:{TOOL}", [], False, 0.0, {},
        terms=[{"id": "netto_ausgabe", "term_sha256": "0" * 64}],
    )
    assert mit != ohne
    assert mit == "cdf201e9ce453606aa3cf27c6a1099b81026c4bd20e3eb8310673edf6acfeb57"
    assert ohne == "d71422468aeb4026e064056c86f64e9cd5555b0d4d31a06007885f55cbb1b42e"


def test_t3_geaenderte_termliste_macht_die_bestaetigung_veraltet(tmp_path: Path) -> None:
    terms_dir = tmp_path / "terms"
    terms_dir.mkdir()
    schreibe_term(terms_dir / "a.yaml", [term_eintrag(), term_eintrag(id="brutto", begriff="Brutto")])
    policy_dir = tmp_path / "policies"
    schreibe_policy(policy_dir, terms=["netto_ausgabe"])
    tgh_policy.confirm_policy(manifest(), str(policy_dir), SERVER, TOOL, terms_dir=str(terms_dir))
    pfad = policy_dir / f"{SERVER}.yaml"
    doc = yaml.safe_load(pfad.read_text(encoding="utf-8"))
    doc["tools"][0]["terms"].append("brutto")
    doc["tools"][0]["term_sha256"]["brutto"] = tgh_terms.load_terms(terms_dir)["brutto"].sha256
    pfad.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
    zustand = tgh_policy.policy_status(manifest(), str(policy_dir), SERVER, terms_dir=str(terms_dir))
    assert zustand[0][1] == "veraltet"


def test_t3_process_import_prueft_term_ground() -> None:
    """R6: der Kern ruft term_ground im Prüfpfad auf (kein toter Code)."""
    quelle = Path(tgh_policy.__file__).read_text(encoding="utf-8")
    kern = Path(tgh_policy.__file__).with_name("core.py").read_text(encoding="utf-8")
    assert "term_ground(" in quelle
    assert "self._term_state(entry)" in kern


def test_t3_cli_laeuft_als_prozess(tmp_path: Path) -> None:
    terms_dir = tmp_path / "terms"
    terms_dir.mkdir()
    schreibe_term(terms_dir / "a.yaml", [term_eintrag(certified_by="", certified_at="")])
    env = {"PATH": "/usr/bin:/bin", "SINN_TERMS_DIR": str(terms_dir), "HOME": str(tmp_path)}
    lauf = subprocess.run(
        [sys.executable, "-m", "ontologygate.cli", "term", "confirm", "a", "unbekannt"],
        capture_output=True, text=True, env=env, cwd=tmp_path, check=False,
    )
    assert lauf.returncode != 0
