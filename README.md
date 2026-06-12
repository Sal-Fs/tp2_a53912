# Retail Vision Intelligence System

Este projeto constitui o **Trabalho Prático #2** da disciplina de Interação com Modelos de Grande Escala (LIACD). Trata-se de um sistema de inteligência visual para o retalho focado na inspeção contínua de prateleiras com memória e orquestração de regras de negócio em linguagem natural.

## 🚀 Funcionalidades Principais

O sistema integra 5 componentes principais:

1. **Shelf Inspector (`src/shelf_inspector.py`)**: Analisa imagens de prateleiras usando o **Google Gemini 1.5 Flash** (visão). Conta com 3 estratégias de *prompting* (Zero-Shot, Chain-of-Thought, Few-Shot) e implementa caching e *rate limiting* para chamadas à API.
2. **Rule Engine (`src/rule_engine.py`)**: Permite aos gestores da loja criarem regras de negócio em linguagem natural (ex: *"Avisa-me se a prateleira de laticínios esvaziar"*), transformando-as em JSON executável e lidando com ambiguidades ativamente.
3. **RAG Memory (`src/rag_memory.py`)**: Fornece contexto histórico sobre as prateleiras através de uma Vector Store (`ChromaDB`) local, recorrendo a embeddings de português (`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`).
4. **Report Generator (`src/report_generator.py`)**: Gera relatórios em Markdown englobando resumo da sessão de inspeção, estado das prateleiras, regras despoletadas, contexto histórico e recomendações do sistema.
5. **Conversational Interface (`src/interface.py`)**: Exponibiliza uma CLI (Command Line Interface) interativa para interagir com o sistema com comandos de inspeção, histórico e relatórios.

## 📁 Estrutura do Repositório

```
tp2/
├── README.md               # Este ficheiro
├── requirements.txt        # Dependências do Python
├── .env.example            # Variáveis de ambiente de exemplo (ex: API_KEY)
├── data/
│   ├── images/             # Dataset de imagens (prateleiras, anomalias, etc.)
│   ├── inspections/        # Registos das inspeções geradas
│   └── rules/              # Regras de negócio persistidas
├── src/
│   ├── shelf_inspector.py  # Análise Multimodal (Gemini Flash)
│   ├── rule_engine.py      # Conversor de NLP para JSON (Regras)
│   ├── rag_memory.py       # Memória Semântica Local (ChromaDB)
│   ├── report_generator.py # Geração de relatórios MD (LLM)
│   └── interface.py        # CLI Interativa
├── prompts/                # Configuração e versionamento dos prompts
├── vectorstore/            # Base de dados vetorial do ChromaDB (Gerada em runtime)
├── cache/                  # Cache de respostas da API
└── evaluate.py             # Script de validação e métricas do sistema
```

## 🛠️ Instalação e Configuração

1. Instale as dependências através do comando:
   ```bash
   pip install -r requirements.txt
   ```

2. Configure a API do Google Gemini:
   - Duplique ou mude o nome de `.env.example` para `.env`
   - Obtenha uma API key em [Google AI Studio](https://aistudio.google.com)
   - Adicione a sua chave no ficheiro `.env` (`GEMINI_API_KEY=sua_chave_aqui`)

3. **Iniciando a Interface CLI**:
   ```bash
   python src/interface.py
   ```

## 🎮 Guia de Uso (CLI Comandos)

Dentro da consola interativa (`> `) pode introduzir:

- **Inspeção Simples**:
  `> inspect Z_S3 --image data/images/test.jpg`
- **Inspeção Múltipla**:
  `> inspect all --images-dir data/images/`
- **Adição de Regras (NLP)**:
  `> add rule "Avisa-me se qualquer zona de bebidas tiver fill rate menor que 40%"`
- **Listagem de Regras**:
  `> list rules`
- **Pesquisa Histórica (RAG)**:
  `> history "Em que dias encontrámos a prateleira de laticínios vazia?"`
- **Geração de Relatórios**:
  `> report --session today`
- Sair:
  `> quit` ou `> exit`

## 📊 Avaliação e Métricas (Harness)

Para calcular as métricas de eficácia (Recall, Precision, Severity Accuracy, e JSON Parse Rate) do *Shelf Inspector* face ao *Ground Truth*, utilize o script de avaliação fornecido na raiz do projeto:

```bash
python evaluate.py --images-dir data/images/ --output evaluation_report.json
```

O script também contém o módulo integrado de `llm_as_judge()` preparado para verificar a qualidade semântica do RAG e Report Generator usando LLM-as-a-judge.

---
**Nota Académica:** Desenvolvido segundo as diretrizes de LIACD (Ano Letivo 2025/2026).
