import pytest

from service_desk.chamados import BancoChamados, Rascunho


def rascunho(**mudancas):
    dados = dict(titulo="VPN não conecta", descricao="Erro após os passos",
                 categoria="Rede", prioridade="Média")
    return Rascunho(**(dados | mudancas))


@pytest.fixture
def banco(tmp_path):
    return BancoChamados(tmp_path / "teste.db")


def test_abre_chamado_com_numero_em_sequencia(banco):
    assert banco.abrir(rascunho()).numero == "DEMO-0001"
    assert banco.abrir(rascunho()).numero == "DEMO-0002"


def test_consulta_devolve_o_que_foi_gravado(banco):
    numero = banco.abrir(rascunho()).numero
    chamado = banco.consultar(numero)
    assert (chamado.titulo, chamado.descricao) == ("VPN não conecta", "Erro após os passos")
    assert (chamado.categoria, chamado.prioridade) == ("Rede", "Média")
    assert chamado.status == "Aberto"


def test_consulta_aceita_minusculas(banco):
    banco.abrir(rascunho())
    assert banco.consultar("demo-0001").numero == "DEMO-0001"


@pytest.mark.parametrize("numero", ["DEMO-0099", "abc", ""])
def test_numero_inexistente_devolve_none(banco, numero):
    assert banco.consultar(numero) is None


def test_chamado_continua_gravado_ao_reabrir_o_banco(tmp_path):
    BancoChamados(tmp_path / "a.db").abrir(rascunho())
    assert BancoChamados(tmp_path / "a.db").consultar("DEMO-0001") is not None


@pytest.mark.parametrize(
    "mudanca", [{"categoria": "Outra coisa"}, {"prioridade": "Urgentíssima"}, {"titulo": "  "}]
)
def test_recusa_rascunho_invalido(mudanca):
    with pytest.raises(ValueError):
        rascunho(**mudanca)


def test_lista_do_mais_novo_para_o_mais_antigo(banco):
    banco.abrir(rascunho(titulo="Primeiro"))
    banco.abrir(rascunho(titulo="Segundo"))
    assert [c.titulo for c in banco.listar()] == ["Segundo", "Primeiro"]
