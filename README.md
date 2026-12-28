# Agente de service desk que roda 100% local

Assistente que tira dúvidas de TI a partir de uma base de conhecimento e abre chamados. O modelo de linguagem roda no próprio computador, pelo Ollama, então as conversas não saem da máquina.

> Projeto de demonstração. A empresa "Aurora", os artigos e os chamados são fictícios.

> **Para testar, você precisa do Python e do Ollama instalados.** Veja [como testar](#como-testar).

## O problema

Boa parte dos chamados de service desk repete dúvidas que já têm resposta documentada. Um chatbot ajuda, mas traz dois riscos: inventar uma solução e abrir chamado errado.

## O que o agente faz

| Situação | Comportamento |
|---|---|
| Existe artigo sobre a dúvida | Responde com os passos e mostra a fonte |
| Os passos não resolveram | Monta um chamado com título, descrição, categoria e prioridade |
| O chamado está pronto | Mostra o rascunho e só abre depois da confirmação |
| O usuário corrige o rascunho | Atualiza e pede confirmação de novo |
| Não existe artigo | Admite que não sabe e oferece abrir um chamado |
| O usuário envia um número, como `DEMO-0001` | Mostra o status do chamado |

## Como funciona

```mermaid
flowchart LR
    U[Usuário] --> T[Chat<br>Streamlit]
    T --> A[Agente<br>regras]
    A --> B[Busca BM25<br>artigos em Markdown]
    A --> M[Modelo local<br>Ollama]
    A --> C[(Chamados<br>SQLite)]
```

1. A busca seleciona até 3 artigos.
2. O modelo escolhe uma ação, em JSON com formato fixo.
3. O código valida a escolha e executa.

## Decisões

- **O modelo sugere e o código decide.** A confirmação do chamado é verificada no código, não no prompt. Mesmo que o modelo erre, ele não consegue abrir um chamado sozinho.
- **Resposta só com fonte válida.** Se o modelo citar um artigo que a busca não trouxe, a resposta é descartada.
- **Ações limitadas pelo contexto.** Sem artigo sobre o assunto, a ação "responder" nem é oferecida ao modelo.
- **Busca por palavras em vez de vetores.** Com 10 artigos, o BM25 é simples, rápido e fácil de explicar. A desvantagem é não reconhecer sinônimos.

## Como testar

### O que você precisa

| Requisito | Para quê |
|---|---|
| [Python](https://www.python.org/downloads/) 3.11 ou mais novo | Rodar o chat |
| [Ollama](https://ollama.com/download) instalado e aberto | Rodar o modelo de IA no seu computador |
| Modelo `qwen3.5:4b`, com cerca de 3 GB | Entender os pedidos e responder |
| Internet | Só para a instalação |

**O chat não responde sem o Ollama.** Não é preciso criar conta nem ter chave de API.

O projeto foi testado no Windows 11, com 16 GB de memória e placa de vídeo de 4 GB. Nessa configuração, as respostas levaram de 5 a 15 segundos, e a primeira passou de 30 segundos. Sem placa de vídeo, tende a ser mais lento.

### Passo a passo

1. Instale o Ollama, abra o programa e baixe o modelo:

   ```
   ollama pull qwen3.5:4b
   ```

2. Baixe este repositório em **Code > Download ZIP**, extraia e abra um terminal na pasta do projeto.

3. Instale as dependências e abra o chat:

   ```
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   .venv\Scripts\python -m streamlit run app.py
   ```

   No Linux e no macOS, troque `.venv\Scripts\python` por `.venv/bin/python`.

4. O navegador abre em `http://localhost:8501`.

### O que experimentar

1. `Minha VPN não conecta` e, depois, `não resolveu`
2. `sim, mas com prioridade baixa`: o rascunho muda, e o chamado ainda não abre
3. `sim` e, depois, `como está o DEMO-0001?` (use o número que aparecer)
4. `qual o cardápio do refeitório?`: não existe artigo sobre isso

### Se algo der errado

| Mensagem ou problema | O que fazer |
|---|---|
| "Não consegui falar com o Ollama" | Abra o Ollama e envie a mensagem de novo |
| "O modelo não está baixado" | Rode `ollama pull qwen3.5:4b` |
| Erro ao criar o `.venv` no Windows | Mova o projeto para um caminho curto, como `C:\projetos` |

Para usar outro modelo do Ollama, defina a variável `SERVICE_DESK_MODELO`.

## Testes

```
pip install -r requirements-dev.txt
pytest
```

Os testes cobrem a busca, os chamados, as regras do agente e a tela. Eles usam um modelo falso, por isso não precisam do Ollama e não medem a qualidade das respostas do modelo real.

## Limitações

- A qualidade das respostas ainda não foi medida. O próximo passo é avaliar 50 pedidos de exemplo.
- Não há login: quem abre o chat vê todos os chamados.
- A busca não entende sinônimos que não estão nos artigos.
- O modelo ainda pode errar a categoria e a prioridade, por isso o usuário revisa o rascunho.
- O modelo ainda pode escrever algo diferente do artigo citado. O texto original fica disponível em "Fonte".

## Próximos passos

1. Avaliação com 50 pedidos e taxa de acerto publicada
2. Integração com uma instância de desenvolvedor do ServiceNow
3. Busca semântica, comparada com a busca atual
