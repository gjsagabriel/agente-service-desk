"""Regras do agente. O modelo é trocado por respostas prontas; busca e banco são reais."""

from pathlib import Path

import pytest

from service_desk.agente import Agente
from service_desk.busca import BaseConhecimento
from service_desk.chamados import BancoChamados
from service_desk.modelo import ErroModelo

PASTA = Path(__file__).parent.parent / "conhecimento"
CHAMADO = {"titulo": "VPN não conecta", "descricao": "Não conecta após os passos.",
           "categoria": "Rede", "prioridade": "Média"}


def decisao(acao, texto="", fonte="", chamado=None):
    return {"acao": acao, "texto": texto, "fonte": fonte, "chamado": chamado or CHAMADO}


class ModeloFalso:
    def __init__(self, *decisoes):
        self.decisoes = list(decisoes)
        self.recebido = []
        self.acoes = set()

    def decidir(self, mensagens, esquema):
        self.recebido.append(mensagens)
        self.acoes = {v["properties"]["acao"]["enum"][0] for v in esquema["anyOf"]}
        proxima = self.decisoes.pop(0)
        if isinstance(proxima, Exception):
            raise proxima
        return proxima


@pytest.fixture
def banco(tmp_path):
    return BancoChamados(tmp_path / "teste.db")


@pytest.fixture
def criar(banco):
    base = BaseConhecimento.carregar(PASTA)
    return lambda *decisoes: Agente(base, banco, ModeloFalso(*decisoes))


def test_duvida_e_respondida_com_a_fonte(criar):
    agente = criar(decisao("responder", "Reinicie a VPN.", "vpn-nao-conecta"))
    resposta = agente.responder("minha vpn não conecta")
    assert "Reinicie a VPN." in resposta.texto
    assert resposta.fonte.titulo == "VPN: erros comuns de conexão"


def test_resposta_com_fonte_inventada_nao_e_mostrada(criar):
    agente = criar(decisao("responder", "Formate o computador.", "artigo-inventado"))
    resposta = agente.responder("minha vpn não conecta")
    assert "Formate" not in resposta.texto
    assert "abrir um chamado" in resposta.texto
    assert resposta.fonte is None


def test_sem_artigo_admite_que_nao_sabe(criar):
    agente = criar(decisao("sem_resposta", "O prato de hoje é lasanha."))
    resposta = agente.responder("qual o cardápio do refeitório?")
    assert "Não encontrei" in resposta.texto
    assert "lasanha" not in resposta.texto


def test_proposta_mostra_o_rascunho_e_nao_abre(criar, banco):
    resposta = criar(decisao("propor_chamado")).responder("abre um chamado, a vpn não conecta")
    assert "VPN não conecta" in resposta.texto
    assert resposta.aguardando_confirmacao
    assert banco.listar() == []


@pytest.mark.parametrize("confirmacao", ["sim", "Sim!", "confirmo", "pode abrir", "ok"])
def test_so_abre_depois_da_confirmacao(criar, banco, confirmacao):
    agente = criar(decisao("propor_chamado"))
    agente.responder("abre um chamado, a vpn não conecta")
    resposta = agente.responder(confirmacao)
    assert "DEMO-0001" in resposta.texto
    assert not resposta.aguardando_confirmacao
    assert [c.titulo for c in banco.listar()] == ["VPN não conecta"]


def test_confirmar_duas_vezes_nao_duplica(criar, banco):
    agente = criar(decisao("propor_chamado"), decisao("conversar", "Certo!"))
    for mensagem in ("abre um chamado de vpn", "sim", "sim"):
        agente.responder(mensagem)
    assert len(banco.listar()) == 1


def test_cancelar_descarta_o_rascunho(criar, banco):
    agente = criar(decisao("propor_chamado"))
    agente.responder("abre um chamado de vpn")
    resposta = agente.responder("não")
    assert "não abri" in resposta.texto.lower()
    assert not resposta.aguardando_confirmacao
    assert banco.listar() == []


def test_correcao_atualiza_o_rascunho_sem_abrir(criar, banco):
    agente = criar(decisao("propor_chamado"),
                   decisao("propor_chamado", chamado=CHAMADO | {"prioridade": "Alta"}))
    agente.responder("abre um chamado de vpn")
    resposta = agente.responder("sim, mas com prioridade alta")
    assert "Alta" in resposta.texto
    assert resposta.aguardando_confirmacao
    assert banco.listar() == []
    agente.responder("sim")
    assert banco.listar()[0].prioridade == "Alta"


def test_rascunho_incompleto_pede_mais_detalhes(criar, banco):
    agente = criar(decisao("propor_chamado", chamado=CHAMADO | {"titulo": ""}))
    resposta = agente.responder("abre um chamado")
    assert "descreva" in resposta.texto.lower()
    assert not resposta.aguardando_confirmacao


def test_consulta_chamado_pelo_numero_sem_usar_o_modelo(criar):
    agente = criar(decisao("propor_chamado"))
    agente.responder("abre um chamado de vpn")
    agente.responder("sim")
    resposta = agente.responder("como está o demo-0001?")
    assert "Aberto" in resposta.texto and "VPN não conecta" in resposta.texto


def test_consulta_de_numero_inexistente(criar):
    assert "Não encontrei o chamado DEMO-0042" in criar().responder("status do DEMO-0042").texto


def test_mensagem_curta_mantem_o_artigo_da_conversa(criar):
    agente = criar(decisao("responder", "Reinicie.", "vpn-nao-conecta"),
                   decisao("responder", "Troque a senha.", "vpn-nao-conecta"))
    agente.responder("minha vpn não conecta")
    assert agente.responder("ainda não funcionou").fonte.id == "vpn-nao-conecta"


def test_falha_do_modelo_vira_aviso_e_permite_tentar_de_novo(criar):
    agente = criar(ErroModelo("Ollama desligado"), decisao("conversar", "Olá!"))
    assert "Ollama desligado" in agente.responder("oi").texto
    assert agente.responder("oi").texto == "Olá!"


def acoes_permitidas(criar, mensagem):
    agente = criar(decisao("conversar", "Certo."))
    agente.responder(mensagem)
    return agente._modelo.acoes


def test_com_artigo_o_modelo_pode_responder(criar):
    assert "responder" in acoes_permitidas(criar, "minha vpn não conecta")


def test_assunto_sem_artigo_nao_permite_responder_nem_perguntar(criar):
    acoes = acoes_permitidas(criar, "qual o cardápio do refeitório?")
    assert acoes == {"propor_chamado", "conversar", "sem_resposta"}


def test_pedido_vago_permite_perguntar(criar):
    assert "perguntar" in acoes_permitidas(criar, "estou com um problema")


@pytest.mark.parametrize("mensagem", ["Minha VPN não conecta", "Esqueci minha senha"])
def test_assunto_no_titulo_do_artigo_nao_permite_dizer_que_nao_sabe(criar, mensagem):
    acoes = acoes_permitidas(criar, mensagem)
    assert "responder" in acoes
    assert "sem_resposta" not in acoes


def test_semelhanca_so_no_texto_ainda_permite_dizer_que_nao_sabe(criar):
    # "celular" aparece no texto de alguns artigos, mas não é o assunto de nenhum.
    assert "sem_resposta" in acoes_permitidas(criar, "quero um celular novo")
