# Exemplo de Execução

Execução do agente sobre o `sample_findings.json`, que contém quatro findings (um por severidade).

## Comando

No `adk web` ou `adk run secops_triage_agent`:

```
Triar os findings do arquivo sample_findings.json
```

## Fluxo interno

1. O agente chama `carregar_findings("sample_findings.json")` e recebe 4 itens.
2. Para cada finding, gera resumo e remediação e chama `criar_card_trello`.
3. Cada card vai para a lista da sua severidade.

## Saída esperada (resumida)

```
Relatorio de triagem
- Criados: 4
- Ignorados (duplicados): 0
- Falhas: 0

Detalhe:
- [CRITICO] SQL Injection no endpoint de login  -> lista Critico   (criado)
- [ALTO] Dependencia com CVE conhecida           -> lista Alto      (criado)
- [MEDIO] Cookie de sessao sem flag HttpOnly      -> lista Medio     (criado)
- [BAIXO] Cabecalho Content-Security-Policy ausente -> lista Baixo  (criado)
```

## Rodando de novo (deduplicação)

Ao executar o mesmo comando uma segunda vez, o fingerprint já existe nos cards do board:

```
Relatorio de triagem
- Criados: 0
- Ignorados (duplicados): 4
- Falhas: 0
```

Nenhum card é duplicado, porque o marcador `[secops:xxxxxxxx]` já está presente nos cards criados na primeira execução.

## Exemplo de card criado

Nome do card:

```
[CRITICO] SQL Injection no endpoint de login [secops:1a2b3c4d]
```

Descrição (gerada pela IA na parte de resumo e remediação):

```
## Resumo
Endpoint de login concatena o parametro de usuario diretamente na query,
permitindo injecao de SQL e acesso nao autorizado a dados.

## Remediacao recomendada
Usar consultas parametrizadas ou ORM, validar e tratar a entrada, e revisar
os logs em busca de tentativas de exploracao.

## Metadados
- Severidade: critico
- Fingerprint: 1a2b3c4d
- Origem: agente de triagem automatizado
```
