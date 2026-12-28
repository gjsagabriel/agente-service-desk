"""Conversa com um modelo local pelo Ollama."""

import json

import requests


class ErroModelo(Exception):
    """Falha com mensagem pronta para mostrar ao usuário."""


class ModeloOllama:
    def __init__(self, nome: str = "qwen3.5:4b", url: str = "http://localhost:11434"):
        self.nome = nome
        self.url = url

    def decidir(self, mensagens: list[dict], esquema: dict) -> dict:
        """Devolve a decisão do modelo no formato JSON do esquema."""
        pedido = {
            "model": self.nome,
            "messages": mensagens,
            "format": esquema,
            "stream": False,
            "think": False,
            "keep_alive": "30m",
            "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 1000},
        }
        try:
            resposta = requests.post(f"{self.url}/api/chat", json=pedido, timeout=180)
            if resposta.status_code == 404:
                raise ErroModelo(
                    f"O modelo não está baixado. Rode: ollama pull {self.nome}")
            resposta.raise_for_status()
        except requests.RequestException as erro:
            raise ErroModelo("Não consegui falar com o Ollama. Confira se ele está aberto.") from erro
        try:
            return json.loads(resposta.json()["message"]["content"])
        except (ValueError, KeyError) as erro:
            raise ErroModelo("O modelo respondeu fora do formato. Envie a mensagem de novo.") from erro
