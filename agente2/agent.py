import os
import json
import csv
from dotenv import load_dotenv

from google.adk.agents import Agent
from google.adk.tools.agent_tool import AgentTool

# Import agente1
from agente1.agent import root_agent as lol_researcher_agent

load_dotenv()

# Paths
OUTPUTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "outputs")
CSV_DIR = os.path.join(OUTPUTS_DIR, "csv")
os.makedirs(CSV_DIR, exist_ok=True)


# === Ferramenta: Listar JSONs disponíveis ===
def list_json_files() -> dict:
    """
    Lista todos os arquivos JSON na pasta outputs.
    
    Returns:
        dict com lista de arquivos JSON disponíveis
    """
    try:
        files = [f for f in os.listdir(OUTPUTS_DIR) if f.endswith(".json")]
        return {"status": "success", "arquivos": files, "total": len(files)}
    except Exception as e:
        return {"status": "error", "message": str(e)}


# === Ferramenta: Converter JSON para CSV ===
def convert_json_to_csv(json_filename: str) -> dict:
    """
    Converte um arquivo JSON de jogador para formato CSV.
    
    Args:
        json_filename: Nome do arquivo JSON (ex: "faker_2025_2027.json")
    
    Returns:
        dict com status e caminho do arquivo CSV gerado
    """
    json_path = os.path.join(OUTPUTS_DIR, json_filename)
    
    if not os.path.exists(json_path):
        return {"status": "error", "message": f"Arquivo não encontrado: {json_filename}"}
    
    try:
        # Lê o JSON
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        games = data.get("games", [])
        if not games:
            return {"status": "error", "message": "Nenhum dado de partidas encontrado no JSON"}
        
        # Extrai os campos do primeiro jogo para headers
        # A estrutura é: games[0]["title"] contém os campos
        first_game = games[0].get("title", {})
        headers = list(first_game.keys())
        
        if not headers:
            return {"status": "error", "message": "Não foi possível extrair headers do JSON"}
        
        # Nome do CSV
        csv_filename = json_filename.replace(".json", ".csv")
        csv_path = os.path.join(CSV_DIR, csv_filename)
        
        # Escreve o CSV
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            
            for game in games:
                game_data = game.get("title", {})
                writer.writerow(game_data)
        
        return {
            "status": "success",
            "message": f"Convertido {json_filename} para CSV!",
            "arquivo_csv": csv_filename,
            "total_linhas": len(games),
            "caminho": csv_path
        }
        
    except Exception as e:
        return {"status": "error", "message": f"Erro na conversão: {str(e)}"}


# === Ferramenta: Converter TODOS os JSONs para CSV ===
def convert_all_jsons_to_csv() -> dict:
    """
    Converte todos os arquivos JSON da pasta outputs para CSV.
    
    Returns:
        dict com status e lista de arquivos convertidos
    """
    try:
        files = [f for f in os.listdir(OUTPUTS_DIR) if f.endswith(".json")]
        
        if not files:
            return {"status": "error", "message": "Nenhum arquivo JSON encontrado"}
        
        convertidos = []
        erros = []
        
        for json_file in files:
            resultado = convert_json_to_csv(json_file)
            if resultado["status"] == "success":
                convertidos.append(resultado["arquivo_csv"])
            else:
                erros.append({"arquivo": json_file, "erro": resultado["message"]})
        
        return {
            "status": "success",
            "message": f"Conversão concluída! {len(convertidos)} arquivos convertidos.",
            "convertidos": convertidos,
            "erros": erros if erros else None
        }
        
    except Exception as e:
        return {"status": "error", "message": str(e)}


# === Wrap agente1 como ferramenta ===
researcher_tool = AgentTool(agent=lol_researcher_agent)


# === AGENTE 2: Orquestrador ===
root_agent = Agent(
    model="gemini-2.5-flash-lite",
    name="lol_data_orchestrator",
    description="Orquestra a coleta de dados de jogadores de LoL e conversão para CSV.",
    instruction="""
    Você é um orquestrador de processamento de dados de League of Legends.
    
    SEU FLUXO DE TRABALHO:
    1. Pergunte ao usuário o nome do jogador (ou jogadores, máximo 5)
    2. Pergunte o período (ano inicial e final)
    3. Use a ferramenta lol_researcher para buscar e salvar os dados
    4. Depois que os JSONs forem salvos, use convert_all_jsons_to_csv para converter todos para CSV
    5. Informe ao usuário os arquivos gerados
    
    FERRAMENTAS:
    - lol_researcher: Use para buscar dados de jogadores (salva JSONs automaticamente)
    - list_json_files(): Lista os JSONs disponíveis na pasta outputs
    - convert_json_to_csv(json_filename): Converte um JSON específico para CSV
    - convert_all_jsons_to_csv(): Converte TODOS os JSONs para CSV
    
    EXEMPLO DE INTERAÇÃO:
    
    Usuário: "Quero dados de jogadores"
    Você: "Qual(is) jogador(es) você quer pesquisar? (máximo 5)"
    Usuário: "Faker e Caps"
    Você: "Qual período? (ano inicial e final)"
    Usuário: "2025 a 2026"
    Você: [usa lol_researcher para buscar Faker 2025-2026]
    Você: [usa lol_researcher para buscar Caps 2025-2026]
    Você: [usa convert_all_jsons_to_csv para converter]
    Você: "Pronto! Salvei os dados de Faker e Caps. Arquivos gerados:
           - JSONs: faker_2025_2026.json, caps_2025_2026.json
           - CSVs: faker_2025_2026.csv, caps_2025_2026.csv"
    
    REGRAS:
    - Sempre pergunte nome e período ANTES de buscar
    - Sempre converta para CSV DEPOIS de salvar os JSONs
    - Responda em português brasileiro
    - Seja conciso e direto
    """,
    tools=[researcher_tool, list_json_files, convert_json_to_csv, convert_all_jsons_to_csv]
)
