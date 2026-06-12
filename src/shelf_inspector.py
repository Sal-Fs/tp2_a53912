import os
import json
import time
import hashlib
from pathlib import Path
import google.generativeai as genai
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError("ERRO: A chave GEMINI_API_KEY não foi encontrada no ficheiro .env")

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-2.5-flash')

# Criar pasta de cache se não existir
CACHE_DIR = Path("cache")
CACHE_DIR.mkdir(exist_ok=True)

def generate_image_hash(image_path):
    """Gera hash MD5 da imagem para o sistema de cache obrigatório."""
    with open(image_path, "rb") as f:
        file_hash = hashlib.md5()
        chunk = f.read(8192)
        while chunk:
            file_hash.update(chunk)
            chunk = f.read(8192)
    return file_hash.hexdigest()

def analyze_shelf(image_path, zone_id="Z_S1", prompt_strategy="A"):
    """
    Analisa a imagem usando a API do Gemini.
    Suporta as 3 Estratégias obrigatórias do guião (A, B e C).
    """
    image_hash = generate_image_hash(image_path)
    cache_file = CACHE_DIR / f"{image_hash}_{prompt_strategy}.json"
    
    if cache_file.exists():
        print(f"✅ [Estratégia {prompt_strategy}] A usar cache local!")
        with open(cache_file, "r", encoding="utf-8") as f:
            return json.load(f)

    print(f"⏳ [Estratégia {prompt_strategy}] A enviar para a API do Gemini...")
    try:
        sample_file = genai.upload_file(path=image_path)
    except Exception as e:
        print(f"❌ Erro ao carregar imagem: {e}")
        return None

    # O SCHEMA JSON COMUM A TODAS AS ESTRATÉGIAS
    json_schema = f"""
    Gera o output ESTRITAMENTE neste formato JSON:
    {{
        "inspection_id": "INS_{int(time.time())}",
        "timestamp": "2026-06-11T22:00:00Z",
        "image_path": "{image_path}",
        "zone_id": "{zone_id}",
        "overall_status": "ok|warning|critical",
        "issues": [
            {{
                "issue_id": "ISS_001",
                "type": "empty_shelf|wrong_product|damaged|misaligned|label_missing|other",
                "location": "ex: prateleira inferior",
                "severity": "low|medium|high",
                "description": "descrição",
                "confidence": 0.0,
                "affected_area_pct": 0.0
            }}
        ],
        "shelf_fill_rate": 0.0,
        "products_detected": ["categorias"],
        "model_reasoning": "raciocínio explícito"
    }}
    """

    # SELEÇÃO DA ESTRATÉGIA DE PROMPTING
    if prompt_strategy == "A":
        # Estratégia A: Zero-shot (Direto ao assunto)
        prompt = f"És um inspetor de retalho. Analisa esta imagem de prateleira.\n{json_schema}"

    elif prompt_strategy == "B":
        # Estratégia B: Chain-of-Thought (Raciocínio explícito guiado)
        prompt = f"""
        És um inspetor de retalho. Analisa esta imagem seguindo estritamente estes passos mentais:
        1. Descreve o que vês na prateleira superior, média e inferior.
        2. Procura ativamente por espaços vazios (gaps).
        3. Verifica se há produtos fora do sítio, caídos ou danificados.
        4. Avalia a percentagem de preenchimento global.
        5. Só depois desta análise, converte as tuas conclusões para o formato JSON final.
        {json_schema}
        """

    elif prompt_strategy == "C":
        # Estratégia C: Few-shot com exemplos textuais
        prompt = f"""
        És um inspetor de retalho. Analisa a imagem com base neste padrão de exemplos de inspeções passadas:
        
        EXEMPLO 1 (Prateleira OK):
        - Observação: Prateleira com garrafas de água alinhadas, fill rate 95%, sem problemas visíveis.
        - Resultado esperado: overall_status="ok", issues=[], shelf_fill_rate=0.95.
        
        EXEMPLO 2 (Prateleira Vazia):
        - Observação: Buraco grande na secção de laticínios, prateleira média direita vazia.
        - Resultado esperado: overall_status="critical", issues=[{{type: "empty_shelf", severity: "high"}}], shelf_fill_rate=0.60.
        
        Agora aplica a mesma lógica à imagem fornecida.
        {json_schema}
        """

    max_retries = 3
    base_delay = 5

    for attempt in range(max_retries):
        try:
            response = model.generate_content(
                [sample_file, prompt],
                generation_config=genai.types.GenerationConfig(temperature=0)
            )
            response_text = response.text.replace("```json", "").replace("```", "").strip()
            result_data = json.loads(response_text)
            
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(result_data, f, indent=4, ensure_ascii=False)
                
            return result_data

        except Exception as e:
            error_msg = str(e)
            if "429" in error_msg and attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)
                print(f"⚠️ Limite de API atingido (429). A aguardar {delay}s antes de tentar novamente... (Tentativa {attempt+1}/{max_retries})")
                time.sleep(delay)
            else:
                print(f"❌ Erro na API: {e}\nResposta bruta: {response.text if 'response' in locals() else 'N/A'}")
                return None

if __name__ == "__main__":
    imagem_teste = "data/images/normal/test_1868.jpg" 
    
    if Path(imagem_teste).exists():
        resultado = analyze_shelf(imagem_teste)
        print("\n=== RESULTADO DA ANÁLISE ===")
        print(json.dumps(resultado, indent=2, ensure_ascii=False))
    else:
        print(f"❌ Imagem não encontrada: {imagem_teste}")
        print("Vai ao explorador de ficheiros, vê o nome exato de uma imagem e atualiza a variável 'imagem_teste'.")