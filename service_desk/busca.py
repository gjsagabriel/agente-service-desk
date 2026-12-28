"""Busca por palavras (BM25) nos artigos da base de conhecimento."""

import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

# Palavras que não dizem qual é o assunto, incluindo respostas como "ainda não funcionou".
IGNORADAS = set(
    """a o as os um uma uns umas de do da dos das em no na nos nas por para pra pro com sem que
    e ou se eu ele ela voce meu minha meus minhas seu sua isso isto este esta esse essa ao aos
    como quando onde qual quais mais muito ja so foi ser estou esta estao tem tenho ter vou
    preciso quero posso pode ajuda ajudar problema oi ola bom boa dia tarde noite obrigado
    obrigada favor sim nao ainda continua funciona funcionou resolveu deu certo nada mesmo
    recebi abrir abra abre chamado chamados use artigo depois antes""".split()
)
TAMANHO_RADICAL = 5  # "travando" e "travar" viram "trava"
K1, B = 1.5, 0.75
PESO_TITULO = 3


def normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in sem_acento if not unicodedata.combining(c))


def termos(texto: str) -> list[str]:
    texto = normalizar(texto).replace("e-mail", "email").replace("wi-fi", "wifi")
    palavras = re.findall(r"[a-z0-9]+", texto)
    return [p[:TAMANHO_RADICAL] for p in palavras if len(p) > 1 and p not in IGNORADAS]


@dataclass(frozen=True)
class Artigo:
    id: str
    titulo: str
    categoria: str
    texto: str

    @classmethod
    def ler(cls, caminho: Path) -> "Artigo":
        _, cabecalho, texto = caminho.read_text(encoding="utf-8").split("---\n", 2)
        campos = dict(linha.split(": ", 1) for linha in cabecalho.strip().splitlines())
        return cls(caminho.stem, campos["titulo"], campos["categoria"], texto.strip())


def assunto_no_titulo(mensagem: str, artigo: Artigo) -> bool:
    return not set(termos(mensagem)).isdisjoint(termos(artigo.titulo))


class BaseConhecimento:
    def __init__(self, artigos: list[Artigo]):
        self.artigos = artigos
        self._contagens = [
            Counter(termos(a.titulo) * PESO_TITULO + termos(a.texto)) for a in artigos
        ]
        self._tamanhos = [c.total() for c in self._contagens]
        self._media = sum(self._tamanhos) / max(len(artigos), 1)
        self._frequencia = Counter(t for c in self._contagens for t in c)

    @classmethod
    def carregar(cls, pasta: Path) -> "BaseConhecimento":
        return cls([Artigo.ler(p) for p in sorted(Path(pasta).glob("*.md"))])

    def buscar(self, pergunta: str, limite: int = 3) -> list[Artigo]:
        consulta = set(termos(pergunta))
        notas = [(self._nota(consulta, i), a) for i, a in enumerate(self.artigos)]
        encontrados = sorted((n for n in notas if n[0] > 0), key=lambda n: -n[0])
        return [artigo for _, artigo in encontrados[:limite]]

    def _nota(self, consulta: set[str], i: int) -> float:
        nota = 0.0
        for termo in consulta:
            vezes = self._contagens[i][termo]
            if not vezes:
                continue
            em_artigos = self._frequencia[termo]
            raridade = math.log(1 + (len(self.artigos) - em_artigos + 0.5) / (em_artigos + 0.5))
            ajuste = K1 * (1 - B + B * self._tamanhos[i] / self._media)
            nota += raridade * vezes * (K1 + 1) / (vezes + ajuste)
        return nota
