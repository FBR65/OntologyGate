"""Legt eine neue Testdatenbank für den ST6-Lauf an (nur Zahlen, wenig Text)."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

ziel = Path(sys.argv[1])
if ziel.exists():
    ziel.unlink()
verbindung = sqlite3.connect(ziel)
verbindung.executescript(
    """
    CREATE TABLE konten (
        id INTEGER PRIMARY KEY,
        iban TEXT,
        saldo REAL,
        inhaber TEXT
    );
    CREATE TABLE buchungen (
        id INTEGER PRIMARY KEY,
        konto_id INTEGER,
        datum TEXT,
        betrag REAL,
        verwendung TEXT
    );
    CREATE TABLE kunden (
        id INTEGER PRIMARY KEY,
        name TEXT,
        kunden_nr INTEGER
    );
    """
)
verbindung.executemany(
    "INSERT INTO konten VALUES (?, ?, ?, ?)",
    [
        (1, "DE89 3704 0044 0532 0130 00", 4210.55, "Muster GmbH"),
        (2, "DE12 5001 0517 5407 3249 31", -820.10, "Beispiel AG"),
    ],
)
buchungen = [
    (i, 1 if i % 3 else 2, f"2026-10-{(i % 28) + 1:02d}", round(-120.5 * i, 2), "Miete")
    for i in range(1, 25)
]
verbindung.executemany("INSERT INTO buchungen VALUES (?, ?, ?, ?, ?)", buchungen)
verbindung.executemany(
    "INSERT INTO kunden VALUES (?, ?, ?)",
    [(i, f"Kunde {i}", 1000 + i) for i in range(1, 9)],
)
verbindung.commit()
verbindung.close()
print(f"angelegt: {ziel}")
