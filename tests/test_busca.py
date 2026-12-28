from pathlib import Path

import pytest

from service_desk.busca import BaseConhecimento

PASTA = Path(__file__).parent.parent / "conhecimento"


@pytest.fixture(scope="module")
def base():
    return BaseConhecimento.carregar(PASTA)


@pytest.mark.parametrize(
    "pergunta, esperado",
    [
        ("minha vpn não conecta", "vpn-nao-conecta"),
        ("esqueci minha senha", "redefinir-senha"),
        ("a impressora está offline", "impressora-nao-imprime"),
        ("meu notebook está travando muito", "computador-lento"),
        ("recebi um email de phishing", "email-suspeito"),
        ("o microfone não funciona na reunião", "reuniao-sem-audio"),
    ],
)
def test_encontra_o_artigo_certo_em_primeiro(base, pergunta, esperado):
    assert base.buscar(pergunta)[0].id == esperado


def test_ignora_acentos_e_maiusculas(base):
    com, sem = base.buscar("REUNIÃO SEM ÁUDIO"), base.buscar("reuniao sem audio")
    assert com[0].id == "reuniao-sem-audio"
    assert [a.id for a in com] == [a.id for a in sem]


def test_assunto_desconhecido_nao_traz_artigo(base):
    assert base.buscar("cardápio do refeitório") == []


def test_mensagem_sem_termos_de_conteudo_nao_traz_artigo(base):
    assert base.buscar("não, ainda não funcionou") == []


def test_respeita_o_limite(base):
    assert len(base.buscar("senha computador email chamado", limite=2)) == 2


def test_artigo_tem_titulo_e_categoria(base):
    artigo = base.buscar("vpn")[0]
    assert artigo.titulo == "VPN: erros comuns de conexão"
    assert artigo.categoria == "Rede"
    assert "titulo:" not in artigo.texto
