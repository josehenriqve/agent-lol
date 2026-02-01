import os
import json
import httpx
from datetime import datetime
from dotenv import load_dotenv

from google.adk.agents import Agent

# Carrega variáveis do arquivo .env
load_dotenv()

# Pasta para salvar os arquivos
OUTPUTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "outputs")
os.makedirs(OUTPUTS_DIR, exist_ok=True)


# === FERRAMENTA PRINCIPAL: Busca e Salva JSON Puro (SÍNCRONO) ===
def fetch_and_save_player(player_name: str, start_year: int = 2025, end_year: int = 2027) -> dict:
    """
    Busca estatísticas de um jogador na API Lol Fandom e salva o JSON completo em arquivo.
    
    Args:
        player_name: Nome do jogador (ex: "Faker", "Caps", "TitaN")
        start_year: Ano inicial para buscar (default: 2025)
        end_year: Ano final para buscar (default: 2027)
    
    Returns:
        dict com status da operação e caminho do arquivo salvo
    """
    # Campos exatos da API
    fields = (
        "OverviewPage,Link,Champion,Kills,Deaths,Assists,SummonerSpells,Gold,CS,"
        "DamageToChampions,VisionScore,Items,RoleBoundItem,Trinket,KeystoneMastery,"
        "KeystoneRune,PrimaryTree,SecondaryTree,Runes,TeamKills,TeamGold,Team,TeamVs,"
        "PlayerWin,DateTime_UTC,DST,Tournament,Role,Role_Number,IngameRole,Side,"
        "UniqueLine,UniqueLineVs,UniqueRole,UniqueRoleVs,GameId,MatchId,GameTeamId,"
        "GameRoleId,GameRoleIdVs,StatsPage"
    )
    
    # Link em minúsculo
    player_link = player_name.lower()
    
    # Datas formatadas
    start_date = f"{start_year}-01-01 00:00:00"
    end_date = f"{end_year}-01-01 00:00:00"
    
    # Where clause - igual a URL de exemplo
    where = f'Link="{player_link}"AND DateTime_UTC >= "{start_date}"AND DateTime_UTC < "{end_date}"'
    
    # URL base
    url = "https://lol.fandom.com/api.php"
    
    params = {
        "action": "cargoquery",
        "tables": "ScoreboardPlayers",
        "fields": fields,
        "where": where,
        "format": "json"
    }
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    try:
        # Requisição SÍNCRONA - sem async/await
        with httpx.Client(timeout=30.0) as client:
            response = client.get(url, params=params, headers=headers)
            response.raise_for_status()
            data = response.json()
            results = data.get("cargoquery", [])
        
        if not results:
            return {
                "status": "error",
                "message": f"Nenhum dado encontrado para '{player_name}' entre {start_year} e {end_year}"
            }
        
        # Monta o JSON final
        output_data = {
            "player": player_name,
            "period": f"{start_year}-{end_year}",
            "total_games": len(results),
            "fetched_at": datetime.now().isoformat(),
            "games": results
        }
        
        # Salva JSON PURO
        filename = f"{player_name.lower()}_{start_year}_{end_year}.json"
        filepath = os.path.join(OUTPUTS_DIR, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        return {
            "status": "success",
            "message": f"Dados de {player_name} salvos com sucesso!",
            "arquivo": filename,
            "total_jogos": len(results),
            "periodo": f"{start_year}-{end_year}"
        }
        
    except Exception as e:
        return {
            "status": "error", 
            "message": f"Erro ao buscar dados: {str(e)}"
        }


# === AGENTE 1: Pesquisador de LoL ===
root_agent = Agent(
    model="gemini-2.5-flash-lite",
    name="lol_researcher",
    description="Pesquisa estatísticas de jogadores de League of Legends e salva em JSON.",
    instruction="""
    Você pesquisa estatísticas de jogadores profissionais de League of Legends.
    
    FERRAMENTA:
    fetch_and_save_player(player_name, start_year, end_year)
    - player_name: Nome do jogador (ex: "Faker", "Caps", "TitaN")  
    - start_year: Ano inicial (ex: 2024)
    - end_year: Ano final (ex: 2025)
    
    REGRAS:
    1. Para cada jogador pedido, chame fetch_and_save_player
    2. Processe TODOS os jogadores, um por vez
    3. Máximo 5 jogadores por vez
    4. Informe os arquivos salvos no final
    
    EXEMPLO:
    Usuário: "Pesquise Faker e Caps em 2024"
    - fetch_and_save_player("Faker", 2024, 2025)
    - fetch_and_save_player("Caps", 2024, 2025)
    - Responder: "Salvei faker_2024_2025.json e caps_2024_2025.json"
    
    Responda em português brasileiro.
    """,
    tools=[fetch_and_save_player]
)
