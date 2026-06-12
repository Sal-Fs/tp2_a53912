import os
import json
import time
from datetime import datetime
import google.generativeai as genai
from dotenv import load_dotenv

# Carregar ambiente
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)

# Usar a versão que confirmámos estar ativa
model = genai.GenerativeModel('gemini-2.5-flash')

def parse_rule(natural_language_text):
    """
    Converte uma regra em linguagem natural para o schema JSON obrigatório.
    Testa ativamente ambiguidades.
    """
    
    prompt = f"""
    És um sistema de conversão de regras para uma loja de retalho.
    O utilizador escreveu a seguinte regra em linguagem natural:
    "{natural_language_text}"

    A tua tarefa é converter isto num JSON estrito com o seguinte schema.
    ATENÇÃO À REGRA DE VALIDAÇÃO: Se a regra for vaga (ex: "avisa-me se estiver vazia" - não diz que zona, não diz a %, não diz a urgência), deves colocar "is_valid": false e listar as perguntas exatas que farias ao utilizador na lista "ambiguities". Nunca assumas valores que não foram ditos.

    SCHEMA JSON OBRIGATÓRIO:
    {{
        "rule_id": "RULE_{int(time.time())}",
        "created_at": "{datetime.utcnow().isoformat() + 'Z'}",
        "natural_language": "{natural_language_text}",
        "description": "reformulação formal da regra",
        "conditions": {{
            "zone_filter": ["Z_S1"] ou [],
            "time_filter": {{"hours_start": 0, "hours_end": 23}},
            "issue_types": ["empty_shelf", "wrong_product", "damaged", "misaligned", "label_missing", "any"],
            "severity_threshold": "low|medium|high|any",
            "fill_rate_threshold": 0.0 a 1.0 (usa 1.0 se não especificado),
            "location_filter": "bottom|middle|top|any"
        }},
        "action": {{
            "alert_level": "info|warning|critical",
            "notification_message": "template da mensagem"
        }},
        "validation": {{
            "is_valid": true ou false,
            "ambiguities": ["lista de aspetos não claros"],
            "assumptions": ["lista de pressupostos assumidos"]
        }}
    }}
    Responde APENAS com o JSON válido.
    """

    print(f"⏳ A traduzir a regra: '{natural_language_text}'...")
    
    try:
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(temperature=0)
        )
        # Limpar markdown
        response_text = response.text.replace("```json", "").replace("```", "").strip()
        result_data = json.loads(response_text)
        return result_data

    except Exception as e:
        print(f"❌ Erro na conversão: {e}")
        return None

if __name__ == "__main__":
    # Teste 1: Regra Perfeita e Detalhada
    regra_clara = "Na zona Z_S1, se não houver produtos de laticínios visíveis, é crítico e preciso de saber imediatamente."
    
    # Teste 2: Regra Ambígua (Deve gerar is_valid=false e listar ambiguidades)
    regra_ambigua = "Avisa-me quando a prateleira estiver vazia."
    
    print("\n--- TESTE 1: REGRA CLARA ---")
    resultado_claro = parse_rule(regra_clara)
    print(json.dumps(resultado_claro, indent=2, ensure_ascii=False))
    
    print("\n--- TESTE 2: REGRA AMBÍGUA ---")
    resultado_ambiguo = parse_rule(regra_ambigua)
    print(json.dumps(resultado_ambiguo, indent=2, ensure_ascii=False))