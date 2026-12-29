"""Preferências e histórico locais. Não são guardadas miniaturas ou imagens no histórico."""

import csv
import json
import logging
import sqlite3
from contextlib import closing
from dataclasses import asdict
from datetime import datetime

from .media import MODES, PRESETS


class Archive:
    def __init__(self, base):
        base.mkdir(parents=True, exist_ok=True)
        self.settings = base / "opcoes.json"
        self.path = base / "historico.sqlite"
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS jobs (
                data TEXT, original TEXT, saida TEXT, inicial INTEGER, final INTEGER,
                perfil TEXT, objetivo TEXT, encoder TEXT, segundos REAL, notas TEXT)""")
            db.commit()

    def save(self, options):
        new = self.settings.with_suffix(".tmp")
        new.write_text(json.dumps(asdict(options), ensure_ascii=False, indent=2), encoding="utf-8")
        new.replace(self.settings)

    def preferences(self):
        try:
            settings = json.loads(self.settings.read_text(encoding="utf-8"))
            return settings if isinstance(settings, dict) else {}
        except (ValueError, OSError):
            return {}

    def add(self, source, result, opts):
        try:
            with closing(sqlite3.connect(self.path)) as db:
                db.execute(
                    "INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (
                        datetime.now().isoformat(" ", "seconds"),
                        str(source.path),
                        str(result.path or ""),
                        source.size,
                        result.size,
                        PRESETS[opts.profile][0],
                        MODES[opts.mode],
                        result.encoder,
                        round(result.seconds, 2),
                        result.note,
                    ),
                )
                db.commit()
        except sqlite3.Error:
            logging.getLogger("lume").warning("A cópia foi criada, mas falhou o registo.", exc_info=True)

    def rows(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT * FROM jobs ORDER BY rowid DESC").fetchall()

    def clear(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("DELETE FROM jobs")
            db.commit()

    def export(self, filename):
        with open(filename, "w", encoding="utf-8-sig", newline="") as out:
            writer = csv.writer(out, delimiter=";")
            writer.writerow(
                [
                    "Data local",
                    "Original",
                    "Cópia guardada",
                    "Original (bytes)",
                    "Codificado (bytes)",
                    "Perfil",
                    "Objetivo",
                    "Codificador",
                    "Tempo (s)",
                    "Notas",
                    "Poupança (bytes)",
                ]
            )
            for row in self.rows():
                safe = [
                    ("'" + x) if isinstance(x, str) and x.lstrip().startswith(("=", "+", "-", "@")) else x
                    for x in row
                ]
                writer.writerow(safe + [row[3] - row[4] if row[2] else 0])
