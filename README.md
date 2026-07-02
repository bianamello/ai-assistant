# ai-assistant

Assistente interno em Python para suporte a times de engenharia. O projeto usa RAG com embeddings da OpenAI, ChromaDB como banco vetorial local, tools para ações simuladas e memória simples de conversa por `conversation_id`.

## Visão Geral

O `ai-assistant` responde perguntas com base em documentos locais e registra tickets mock em arquivo JSON. A aplicação roda via CLI e organiza o fluxo em duas tools principais:

- `buscar_documentacao`: consulta a base vetorial, recupera trechos relevantes dos documentos e usa a LLM para responder com contexto interno.
- `abrir_solicitacao_suporte_mock`: cria um ticket local em `data/mock_tickets.json` e retorna o ID da solicitação.

A saída do assistente segue sempre o formato:

```text
Resposta: <texto principal>
Fonte: <documento ou tool>
```

## Arquitetura

- `app/main.py`: CLI do assistente.
- `app/assistant.py`: roteamento entre tools, memória de conversa e formatação da resposta.
- `app/llm_client.py`: cliente OpenAI-compatible para respostas de texto, JSON estruturado e embeddings.
- `app/vector_store.py`: integração com ChromaDB persistente.
- `app/ingest.py`: ingestão de documentos Markdown para o banco vetorial.
- `app/memory.py`: histórico em memória por `conversation_id`.
- `app/prompts.py`: prompts usados pela LLM.
- `app/tools/buscar_documentacao.py`: tool de RAG para documentação.
- `app/tools/abrir_solicitacao_suporte_mock.py`: tool de criação de ticket mock.
- `docs/`: documentos internos em Markdown.
- `data/mock_tickets.json`: armazenamento local dos tickets mock.
- `tests/`: testes unitários.

## Estrutura Do Projeto

```text
ai-assistant/
├── app/
│   ├── main.py
│   ├── assistant.py
│   ├── ingest.py
│   ├── llm_client.py
│   ├── memory.py
│   ├── prompts.py
│   ├── vector_store.py
│   ├── tools/
│   └── utils/
├── docs/
├── data/
├── tests/
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Testes unitários

Execute:

```bash
pytest
```

Os testes unitários usam doubles/mocks e não chamam a API real da OpenAI.


## Fluxo De Funcionamento

1. Os documentos Markdown em `docs/` são ingeridos.
2. A ingestão divide os documentos em chunks.
3. O cliente OpenAI gera embeddings para cada chunk.
4. Os chunks e embeddings são persistidos no ChromaDB local.
5. A CLI recebe uma pergunta ou solicitação do usuário.
6. Pedidos explícitos de chamado acionam `abrir_solicitacao_suporte_mock`.
7. As demais perguntas acionam `buscar_documentacao`.
8. A tool de documentação recupera contexto semanticamente relevante e envia esse contexto para a LLM gerar a resposta.

## 1- Instalação

Crie e ative um ambiente virtual:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Instale as dependências:

```bash
pip install -r requirements.txt
```

O projeto inclui dependências de compatibilidade para Python 3.8. `pysqlite3-binary` fornece uma versão de SQLite compatível com o ChromaDB quando o SQLite do sistema é antigo, e `posthog>=2.4.0,<3` evita uma dependência transitiva incompatível com Python 3.8.

## 2- Configuração

Crie o arquivo `.env`:

```bash
cp .env.example .env
```

Configure as variáveis:

```env
OPENAI_API_KEY=sua_chave
OPENAI_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
OPENAI_BASE_URL=https://api.openai.com/v1
DEFAULT_REQUESTER=usuario_cli
CHROMA_PERSIST_DIR=.chroma
CHROMA_COLLECTION=internal_docs
```

## 3- Ingestão De Documentos

Execute a ingestão antes de usar perguntas baseadas em documentação:

```bash
python -m app.ingest --reset
```

O comando lê os arquivos em `docs/`, gera chunks, calcula embeddings e grava tudo no ChromaDB local. Use `--reset` para recriar a collection antes de indexar novamente.

Sempre que um documento em `docs/` for alterado, execute a ingestão novamente:

```bash
python -m app.ingest --reset
```

Se a OpenAI API retornar `quota insuficiente`, a ingestão não conseguirá gerar embeddings. Nesse caso, verifique billing, créditos e limites do projeto na plataforma da OpenAI antes de rodar o comando novamente.

## 4- Uso Da CLI

4.1- Iniciar modo conversa:

```bash
python -m app.main --conversation-id demo
```

No modo conversa, digite uma pergunta sobre um documento existente na pasta `docs/`:

```text
Como configurar etapas de pipeline no CI/CD?
```

Para abrir um ticket mock, digite:

```text
Abra um ticket porque o pipeline falhou na etapa de testes.
```

Para encerrar, digite:

```text
sair
```

4.2 - Voce também pode executar os comandos fora do modo conversa:

Fazer uma pergunta:

```bash
python -m app.main --question "Como configurar etapas de pipeline no CI/CD?"
```

Abrir um ticket mock:

```bash
python -m app.main --question "Abra um ticket porque o pipeline falhou na etapa de testes." --requester "Seu_nome"
```

Conferir que o ticket foi registrado:
```bash
cat data/mock_tickets.json
```

## Memória De Conversa

O parâmetro `--conversation-id` agrupa mensagens dentro do mesmo processo da CLI. O assistente usa esse histórico para dar continuidade à conversa e para enriquecer tickets criados depois de perguntas anteriores.

Exemplo:

```text
Você: Como organizar testes unitários?
Você: E como devo pensar em cobertura?
Você: Abra um ticket para revisar isso no meu projeto.
```

A memória é mantida em RAM e não é persistida entre execuções da aplicação.

## 5- Exemplos

Perguntas sobre documentação interna:

```text
Como devo organizar testes unitários?
Qual a orientação sobre cobertura de testes?
Como configurar as etapas de um pipeline de CI/CD?
```

Pedidos de ticket:

```text
Abra um ticket porque o deploy falhou.
Crie um chamado para investigar erro no pipeline.
Registre uma solicitação sobre falha nos testes.
```

Quando a documentação não tiver contexto suficiente, o assistente informa isso na resposta. Quando a LLM, embeddings ou API estiverem indisponíveis, a mensagem inclui o motivo técnico quando disponível.
