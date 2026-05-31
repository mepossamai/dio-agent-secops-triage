# Resultados e Análise

Registro das decisões de design do agente, do que funcionou e das limitações conhecidas.

## Objetivo

Automatizar a etapa repetitiva da triagem de vulnerabilidades: ler findings, escrever resumo e remediação, e abrir os cards de acompanhamento, deixando o analista focar na análise e na correção.

## Decisões de design

**IA para texto e roteamento, código para integração.**
O modelo é bom para resumir e recomendar, mas é instável para tarefas determinísticas como deduplicar e escolher a lista certa. Por isso a integração com o Trello e a deduplicação ficaram em tools de Python, e o modelo cuida do que é linguagem.

**Deduplicação por fingerprint.**
Um SHA1 curto de título e severidade vira um marcador embutido no nome do card. Antes de criar, o agente verifica se o marcador já existe no board. Isso torna a execução idempotente: rodar duas vezes não gera cards repetidos.

**Falhas controladas.**
Falta de credencial, lista inexistente ou erro de rede retornam um status em vez de uma exceção. O agente segue para o próximo finding e reporta no final, o que é mais útil em um fluxo automatizado.

**Configuração por ambiente.**
Credenciais e nomes de lista vêm do `.env`. Nada sensível fica no código nem no repositório.

## O que funcionou bem

- A divisão entre IA e tools deixou a parte crítica (criação de card) previsível e testável sem depender do modelo.
- A deduplicação evitou ruído ao reprocessar o mesmo arquivo de findings.
- O mapeamento de severidade para lista organizou o board sem intervenção manual.

## Limitações conhecidas

- O agente depende da qualidade do arquivo de findings. Entrada inconsistente gera resumo inconsistente.
- A severidade usada é a que vem no finding. O agente não recalcula severidade por conta própria.
- Não há atualização de cards existentes: findings já triados são apenas ignorados, não atualizados.
- O fingerprint considera título e severidade. Se o título mudar, o agente trata como um novo finding.

## Próximos passos possíveis

- Aceitar entrada direta de scanners comuns (SARIF, JSON de dependabot, saída de SAST) sem conversão manual.
- Atualizar cards existentes quando o status do finding mudar, em vez de só ignorar.
- Adicionar uma tool de notificação (e-mail ou chat) para findings críticos.
