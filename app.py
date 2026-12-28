"""Chat do agente de service desk. Para abrir: streamlit run app.py"""

import os
from pathlib import Path

import streamlit as st

from service_desk.agente import Agente, Resposta
from service_desk.busca import BaseConhecimento
from service_desk.chamados import BancoChamados
from service_desk.modelo import ModeloOllama

PASTA = Path(__file__).parent
BANCO = Path(os.getenv("SERVICE_DESK_BANCO", PASTA / "chamados.db"))
MODELO = os.getenv("SERVICE_DESK_MODELO", "qwen3.5:4b")
EXEMPLOS = ["Minha VPN não conecta", "Esqueci minha senha", "Preciso de acesso a um sistema"]

st.set_page_config(page_title="Service desk Aurora", page_icon=":material/support_agent:")

# O Streamlit declara a página como inglês. Sem isto, o tradutor do navegador
# reescreve o texto em português e troca os ícones por palavras.
st.html(
    """<script>
    document.documentElement.lang = "pt-BR";
    document.documentElement.translate = false;
    document.documentElement.classList.add("notranslate");
    </script>""",
    unsafe_allow_javascript=True,
)

banco = BancoChamados(BANCO)
if "agente" not in st.session_state:
    base = BaseConhecimento.carregar(PASTA / "conhecimento")
    st.session_state.agente = Agente(base, banco, ModeloOllama(MODELO))
    st.session_state.conversa = []
conversa: list[tuple[str, Resposta]] = st.session_state.conversa


def mostrar(resposta: Resposta) -> None:
    st.markdown(resposta.texto)
    if resposta.fonte:
        with st.expander(f"Fonte: {resposta.fonte.titulo}"):
            st.markdown(resposta.fonte.texto)


st.title("Service desk Aurora")

st.caption("Demonstração com empresa e dados fictícios. O modelo roda neste computador.")

mensagem = st.chat_input("Descreva o problema ou envie o número de um chamado")

if not conversa and not mensagem:
    for coluna, exemplo in zip(st.columns(len(EXEMPLOS)), EXEMPLOS):
        if coluna.button(exemplo, width="stretch"):
            mensagem = exemplo

for pergunta, resposta in conversa:
    st.chat_message("user").markdown(pergunta)
    with st.chat_message("assistant"):
        mostrar(resposta)

if conversa and conversa[-1][1].aguardando_confirmacao and not mensagem:
    abrir, cancelar = st.columns(2)
    if abrir.button("Abrir chamado", type="primary", width="stretch"):
        mensagem = "sim"
    if cancelar.button("Cancelar", width="stretch"):
        mensagem = "não"

if mensagem:
    st.chat_message("user").markdown(mensagem)
    with st.chat_message("assistant"), st.spinner("Pensando..."):
        conversa.append((mensagem, st.session_state.agente.responder(mensagem)))
    st.rerun()

with st.sidebar:
    st.header("Chamados")
    chamados = banco.listar()
    if not chamados:
        st.caption("Nenhum chamado aberto ainda.")
    for c in chamados:
        st.markdown(f"**{c.numero}** · {c.status}  \n{c.titulo}  \n{c.categoria}, prioridade {c.prioridade.lower()}")
