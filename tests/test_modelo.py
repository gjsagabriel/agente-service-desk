import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest

from service_desk.modelo import ErroModelo, ModeloOllama


@pytest.fixture
def servidor():
    """Servidor HTTP local que imita o Ollama."""
    estado = {"status": 200, "conteudo": "{}", "pedido": None}

    class Rota(BaseHTTPRequestHandler):
        def do_POST(self):
            corpo = self.rfile.read(int(self.headers["Content-Length"]))
            estado["pedido"] = json.loads(corpo)
            self.send_response(estado["status"])
            self.end_headers()
            self.wfile.write(json.dumps({"message": {"content": estado["conteudo"]}}).encode())

        def log_message(self, *args):
            pass

    http = HTTPServer(("127.0.0.1", 0), Rota)
    Thread(target=http.serve_forever, daemon=True).start()
    estado["url"] = f"http://127.0.0.1:{http.server_port}"
    yield estado
    http.shutdown()
    http.server_close()


def test_envia_o_esquema_e_devolve_a_decisao(servidor):
    servidor["conteudo"] = '{"acao": "conversar"}'
    modelo = ModeloOllama("modelo-x", servidor["url"])
    assert modelo.decidir([{"role": "user", "content": "oi"}], {"type": "object"}) == {"acao": "conversar"}
    assert servidor["pedido"]["model"] == "modelo-x"
    assert servidor["pedido"]["format"] == {"type": "object"}


def test_ollama_desligado():
    with pytest.raises(ErroModelo, match="Ollama"):
        ModeloOllama("x", "http://127.0.0.1:9").decidir([], {})


def test_modelo_nao_baixado(servidor):
    servidor["status"] = 404
    with pytest.raises(ErroModelo, match="ollama pull modelo-x"):
        ModeloOllama("modelo-x", servidor["url"]).decidir([], {})


def test_resposta_que_nao_e_json(servidor):
    servidor["conteudo"] = '{"acao": "resp'
    with pytest.raises(ErroModelo, match="de novo"):
        ModeloOllama("x", servidor["url"]).decidir([], {})
