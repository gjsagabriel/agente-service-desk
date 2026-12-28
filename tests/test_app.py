"""Abre a tela de verdade (sem navegador), com um modelo falso no lugar do Ollama."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from service_desk import modelo

APP = str(Path(__file__).parent.parent / "app.py")
CHAMADO = {"titulo": "VPN não conecta", "descricao": "Não conecta.",
           "categoria": "Rede", "prioridade": "Média"}


@pytest.fixture
def tela(monkeypatch, tmp_path):
    monkeypatch.setenv("SERVICE_DESK_BANCO", str(tmp_path / "tela.db"))

    def abrir(decisao):
        monkeypatch.setattr(modelo.ModeloOllama, "decidir", lambda *_: decisao)
        return AppTest.from_file(APP, default_timeout=20).run()

    return abrir


def textos(at):
    return " ".join(m.value for m in at.markdown)


def test_mostra_a_resposta_e_a_fonte(tela):
    at = tela({"acao": "responder", "texto": "Reinicie a VPN.", "fonte": "vpn-nao-conecta"})
    at.chat_input[0].set_value("minha vpn não conecta").run()
    assert not at.exception
    assert "Reinicie a VPN." in textos(at)
    assert "VPN: erros comuns de conexão" in at.expander[0].label


def test_botao_confirma_e_o_chamado_aparece_na_lateral(tela):
    at = tela({"acao": "propor_chamado", "chamado": CHAMADO})
    at.chat_input[0].set_value("abre um chamado de vpn").run()
    assert "DEMO-0001" not in textos(at)
    next(b for b in at.button if b.label == "Abrir chamado").click().run()
    assert not at.exception
    assert "DEMO-0001" in " ".join(m.value for m in at.sidebar.markdown)
    assert all(b.label != "Abrir chamado" for b in at.button)
