"""Chamados de demonstração, gravados em SQLite."""

import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

CATEGORIAS = ("Rede", "Acesso", "Equipamento", "E-mail", "Software", "Segurança", "Outros")
PRIORIDADES = ("Baixa", "Média", "Alta")
FORMATO_NUMERO = re.compile(r"\bDEMO-(\d+)\b", re.IGNORECASE)


@dataclass(frozen=True)
class Rascunho:
    titulo: str
    descricao: str
    categoria: str
    prioridade: str

    def __post_init__(self):
        if not self.titulo.strip() or not self.descricao.strip():
            raise ValueError("título e descrição são obrigatórios")
        if self.categoria not in CATEGORIAS:
            raise ValueError(f"categoria inválida: {self.categoria}")
        if self.prioridade not in PRIORIDADES:
            raise ValueError(f"prioridade inválida: {self.prioridade}")


@dataclass(frozen=True)
class Chamado:
    id: int
    titulo: str
    descricao: str
    categoria: str
    prioridade: str
    status: str
    aberto_em: str

    @property
    def numero(self) -> str:
        return f"DEMO-{self.id:04d}"


class BancoChamados:
    def __init__(self, caminho: Path):
        self._caminho = caminho
        with closing(self._conectar()) as con, con:
            con.execute(
                """CREATE TABLE IF NOT EXISTS chamados (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    titulo TEXT NOT NULL, descricao TEXT NOT NULL,
                    categoria TEXT NOT NULL, prioridade TEXT NOT NULL,
                    status TEXT NOT NULL, aberto_em TEXT NOT NULL)"""
            )

    def _conectar(self) -> sqlite3.Connection:
        return sqlite3.connect(self._caminho)

    def abrir(self, r: Rascunho) -> Chamado:
        valores = (r.titulo, r.descricao, r.categoria, r.prioridade, "Aberto",
                   datetime.now().isoformat(timespec="seconds"))
        with closing(self._conectar()) as con, con:
            cursor = con.execute(
                "INSERT INTO chamados (titulo, descricao, categoria, prioridade, status, aberto_em)"
                " VALUES (?, ?, ?, ?, ?, ?)", valores)
            return Chamado(cursor.lastrowid, *valores)

    def consultar(self, numero: str) -> Chamado | None:
        formato = FORMATO_NUMERO.fullmatch(numero.strip())
        if not formato:
            return None
        with closing(self._conectar()) as con:
            linha = con.execute(
                "SELECT * FROM chamados WHERE id = ?", (int(formato[1]),)).fetchone()
        return Chamado(*linha) if linha else None

    def listar(self) -> list[Chamado]:
        with closing(self._conectar()) as con:
            return [Chamado(*l) for l in con.execute("SELECT * FROM chamados ORDER BY id DESC")]
