# Agente de Triagem de Vulnerabilidades com Python e IA

![DIO](https://img.shields.io/static/v1?label=DIO&message=Education&color=E94D5F&labelColor=202024)
![Python](https://img.shields.io/static/v1?label=Python&message=3.9%2B&color=E94D5F&labelColor=202024)
![Stack](https://img.shields.io/static/v1?label=Stack&message=google--adk%20%2B%20Trello&color=E94D5F&labelColor=202024)

Eu desenvolvi um agente em Python que automatiza a triagem de vulnerabilidades de um time de AppSec. Ele lê um arquivo de findings de scanner, usa IA para resumir e recomendar a remediação de cada item, e cria automaticamente um card no Trello na lista correspondente à severidade, sem duplicar.

A ideia foi tirar do analista a parte repetitiva do processo (ler finding por finding, escrever resumo, abrir card manualmente) e deixar a IA tratar a leitura e o texto, enquanto a integração com o Trello fica determinística e auditável.

## O que o agente faz

1. Lê os findings de um arquivo JSON gerado por um scanner.
2. Para cada finding, usa o modelo (Gemini via google-adk) para escrever um resumo objetivo e uma recomendação de remediação.
3. Cria um card no Trello na lista da severidade (Crítico, Alto, Médio, Baixo).
4. Evita duplicatas usando um fingerprint estável por finding.
5. Entrega um relatório do que foi criado, ignorado ou falhou.

## Divisão de responsabilidades

- **IA (google-adk + Gemini):** leitura dos findings, resumo, recomendação de remediação e decisão de roteamento.
- **Tools em Python (py-trello):** integração com o Trello, mapeamento de severidade para lista e deduplicação. Parte determinística e testável, sem depender do modelo.

```mermaid
flowchart LR
    A[findings.json do scanner] --> B[Tool: carregar_findings]
    B --> C[Agente IA: resume e recomenda]
    C --> D[Tool: criar_card_trello]
    D --> E{Fingerprint ja existe?}
    E -->|Sim| F[Ignora duplicata]
    E -->|Nao| G[Cria card na lista da severidade]
```

## Estrutura do repositório

```
dio-agent-secops-triage/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── sample_findings.json
├── exemplos.md
├── resultados.md
└── secops_triage_agent/
    ├── __init__.py
    └── agent.py
```

## Pré-requisitos

- Python 3.9 ou superior
- pip
- Conta no Trello com um board
- Chave de API do Gemini (Google AI Studio)

## Instalação

```bash
pip install -r requirements.txt
```

## Configuração

Copie o arquivo de exemplo e preencha suas credenciais:

```bash
cp .env.example .env
```

O arquivo `.env` nunca deve ser commitado. Ele já está no `.gitignore`.

### Passo 1: Criar o aplicativo (Power-Up) no Trello

1. Acesse o portal de Power-Ups: `https://trello.com/power-ups/admin/`
2. Faça login e clique em **New** para criar um novo Power-Up.
3. Preencha nome, workspace e e-mail de contato. A URL de conector iframe pode ficar em branco para uso somente de API.

### Passo 2: Obter a API Key

1. Na página de gerenciamento do Power-Up, localize a seção **API Key**.
2. Copie a chave e guarde em local seguro. Ela vai em `TRELLO_API_KEY`.

### Passo 3: Gerar o Token de autorização

1. Monte a URL abaixo trocando `SUA_API_KEY` pela sua chave:

```
https://trello.com/1/authorize?expiration=never&name=AgenteSecOps&scope=read,write&response_type=token&key=SUA_API_KEY
```

2. Abra a URL no navegador, revise as permissões e clique em **Permitir**.
3. Copie o token exibido. Ele vai em `TRELLO_TOKEN`.

### Passo 4: Obter o ID do board

1. Abra o board no navegador e adicione `.json` ao final da URL.
2. O campo `id` no início do JSON é o `TRELLO_BOARD_ID`.
3. Garanta que o board tenha listas com os nomes configurados no `.env` (por padrão: Critico, Alto, Medio, Baixo e Backlog).

### Passo 5: Configurar o modelo (Gemini)

1. Gere uma chave no Google AI Studio.
2. Coloque em `GOOGLE_API_KEY`.

## Como executar

A forma mais simples é pela interface do ADK:

```bash
adk web
```

Selecione o agente `secops_triage_agent` e envie um comando como:

```
Triar os findings do arquivo sample_findings.json
```

Ou rode direto no terminal:

```bash
adk run secops_triage_agent
```

O agente vai ler os findings, gerar os textos com a IA e criar os cards no seu board do Trello.

## Lógica de automação

- **Roteamento por severidade:** cada severidade é mapeada para uma lista do board, configurável pelo `.env`.
- **Deduplicação:** o agente calcula um fingerprint (SHA1 curto) a partir do título e da severidade e embute um marcador no nome do card. Antes de criar, verifica se já existe um card com o mesmo marcador, evitando reprocessamento.
- **Tratamento de erro:** falta de credencial, lista inexistente ou erro de rede retornam um status controlado em vez de derrubar a execução, e entram no relatório final.

## Riscos de segurança associados

- **Vazamento de credenciais:** a API Key e o Token do Trello dão acesso de escrita ao board. Mantenha o `.env` fora do versionamento e prefira tokens com escopo mínimo e expiração quando possível.
- **Exposição de dados sensíveis em cards:** findings podem conter informação interna. Restrinja o acesso ao board e evite colar payloads ou segredos reais nas descrições.
- **Abuso do token:** um token sem expiração comprometido permite criação e edição de cards. Rotacione o token periodicamente e revogue em caso de suspeita.

## Stack

- google-adk para o agente e a orquestração com o modelo
- py-trello para a integração com a API do Trello
- python-dotenv para carregar as credenciais# dio-agent-secops-triage
