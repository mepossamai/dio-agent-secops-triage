"""
Agente de triagem de vulnerabilidades.

Lê um arquivo de findings de um scanner, usa o modelo (IA) para resumir e
recomendar a remediacao de cada item e cria um card no Trello na lista
correspondente a severidade, sem duplicar.

A divisao de responsabilidades e:
- IA (Gemini via google-adk): le os findings, resume, sugere remediacao e
  decide o roteamento.
- Tools (Python + py-trello): integracao deterministica com o Trello,
  mapeamento de severidade para lista e deduplicacao por fingerprint.
"""

import hashlib
import json
import os

from google.adk.agents import Agent

try:
    from trello import TrelloClient
except Exception:  # py-trello ausente no ambiente
    TrelloClient = None


# Mapeamento de severidade para o nome da lista no board do Trello.
MAPA_LISTAS = {
    "critico": os.getenv("LISTA_CRITICO", "Critico"),
    "crítico": os.getenv("LISTA_CRITICO", "Critico"),
    "alto": os.getenv("LISTA_ALTO", "Alto"),
    "medio": os.getenv("LISTA_MEDIO", "Medio"),
    "médio": os.getenv("LISTA_MEDIO", "Medio"),
    "baixo": os.getenv("LISTA_BAIXO", "Baixo"),
}


def _cliente_trello():
    """Cria o cliente do Trello a partir das variaveis de ambiente."""
    if TrelloClient is None:
        raise RuntimeError("py-trello nao esta instalado.")
    api_key = os.getenv("TRELLO_API_KEY")
    token = os.getenv("TRELLO_TOKEN")
    if not api_key or not token:
        raise RuntimeError(
            "Defina TRELLO_API_KEY e TRELLO_TOKEN no arquivo .env."
        )
    return TrelloClient(api_key=api_key, token=token)


def _fingerprint(titulo: str, severidade: str) -> str:
    """Gera um identificador curto e estavel para deduplicacao."""
    base = f"{titulo.strip().lower()}|{severidade.strip().lower()}"
    return hashlib.sha1(base.encode("utf-8")).hexdigest()[:8]


def carregar_findings(caminho: str) -> dict:
    """Carrega um arquivo JSON com findings de vulnerabilidade.

    Args:
        caminho: caminho do arquivo JSON com a lista de findings.

    Returns:
        Um dicionario com a chave "findings" contendo a lista de itens.
    """
    if not os.path.exists(caminho):
        return {"status": "erro", "mensagem": f"Arquivo nao encontrado: {caminho}"}
    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except json.JSONDecodeError as erro:
        return {"status": "erro", "mensagem": f"JSON invalido: {erro}"}

    findings = dados.get("findings", dados if isinstance(dados, list) else [])
    return {"status": "ok", "total": len(findings), "findings": findings}


def criar_card_trello(
    titulo: str, severidade: str, resumo: str, remediacao: str
) -> dict:
    """Cria um card no Trello na lista da severidade, sem duplicar.

    Args:
        titulo: titulo curto da vulnerabilidade.
        severidade: uma de critico, alto, medio ou baixo.
        resumo: resumo objetivo do finding gerado pela IA.
        remediacao: recomendacao de correcao gerada pela IA.

    Returns:
        Um dicionario com o status da operacao.
    """
    try:
        cliente = _cliente_trello()
    except RuntimeError as erro:
        return {"status": "erro", "mensagem": str(erro)}

    board_id = os.getenv("TRELLO_BOARD_ID")
    if not board_id:
        return {"status": "erro", "mensagem": "Defina TRELLO_BOARD_ID no .env."}

    sev = severidade.strip().lower()
    nome_lista = MAPA_LISTAS.get(sev, os.getenv("LISTA_PADRAO", "Backlog"))
    fp = _fingerprint(titulo, severidade)
    marcador = f"[secops:{fp}]"

    try:
        board = cliente.get_board(board_id)

        # Deduplicacao: se ja existe um card com o mesmo fingerprint, ignora.
        for card in board.open_cards():
            if marcador in card.name:
                return {
                    "status": "ignorado",
                    "motivo": "card ja existe (fingerprint duplicado)",
                    "fingerprint": fp,
                }

        # Localiza a lista alvo pelo nome.
        lista_alvo = None
        for lista in board.open_lists():
            if lista.name.strip().lower() == nome_lista.strip().lower():
                lista_alvo = lista
                break
        if lista_alvo is None:
            return {
                "status": "erro",
                "mensagem": f"Lista '{nome_lista}' nao encontrada no board.",
            }

        nome_card = f"[{severidade.upper()}] {titulo} {marcador}"
        descricao = (
            f"## Resumo\n{resumo}\n\n"
            f"## Remediacao recomendada\n{remediacao}\n\n"
            f"## Metadados\n"
            f"- Severidade: {severidade}\n"
            f"- Fingerprint: {fp}\n"
            f"- Origem: agente de triagem automatizado"
        )
        card = lista_alvo.add_card(name=nome_card, desc=descricao)
        return {
            "status": "criado",
            "lista": nome_lista,
            "fingerprint": fp,
            "card_url": getattr(card, "url", ""),
        }
    except Exception as erro:  # erros de rede ou de API do Trello
        return {"status": "erro", "mensagem": f"Falha ao falar com o Trello: {erro}"}


INSTRUCAO = """
Voce e um agente de triagem de vulnerabilidades de um time de AppSec.

Seu fluxo de trabalho e:
1. Quando receber um caminho de arquivo, chame carregar_findings para ler os findings.
2. Para cada finding da lista, faca o seguinte:
   a. Escreva um resumo objetivo de no maximo 3 linhas, em portugues.
   b. Escreva uma recomendacao de remediacao curta e pratica.
   c. Use a severidade informada no finding (critico, alto, medio ou baixo).
   d. Chame criar_card_trello com titulo, severidade, resumo e remediacao.
3. Ao final, apresente um relatorio com quantos cards foram criados, quantos
   foram ignorados por duplicidade e quantos falharam.

Regras:
- Nao invente CVEs, hashes ou dados que nao estejam no finding.
- Mantenha o resumo e a remediacao factuais e curtos.
- Se uma tool retornar erro, registre no relatorio final e siga para o proximo.
"""

root_agent = Agent(
    name="secops_triage_agent",
    model=os.getenv("ADK_MODEL", "gemini-2.0-flash"),
    description="Agente que tria findings de vulnerabilidade e cria cards no Trello.",
    instruction=INSTRUCAO,
    tools=[carregar_findings, criar_card_trello],
)
