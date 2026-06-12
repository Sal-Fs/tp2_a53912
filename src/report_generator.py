import os
import json
from datetime import datetime
import google.generativeai as genai
from dotenv import load_dotenv

# Carregar ambiente
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel('gemini-2.5-flash')

def generate_markdown_report(inspections_data, historical_context="Sem histórico relevante.", triggered_rules=[]):
    """
    Gera um relatório Markdown com as 5 secções obrigatórias do guião.
    """
    
    prompt = f"""
    És um gestor de operações de retalho de alto nível. Com base nos dados fornecidos, escreve um relatório rigorosamente em formato Markdown.
    NÃO inventes dados que não estejam no JSON fornecido.
    
    OBRIGATÓRIO TER EXATAMENTE ESTAS 5 SECÇÕES:
    
    ### 1. Sumário Executivo
    Escreve no máximo 150 palavras. Resume o estado geral, número de zonas inspecionadas, issues críticos e warnings. Usa linguagem direta e acionável.

    ### 2. Problemas por Zona
    Para cada zona com problemas, faz uma lista com: o problema, severidade, fill rate.

    ### 3. Regras Disparadas
    Lista as regras que foram ativadas nesta sessão e a ação gerada.

    ### 4. Contexto Histórico Relevante
    Relaciona os problemas de hoje com este contexto histórico: {historical_context}. Se não houver contexto útil, indica isso.

    ### 5. Recomendações
    Exatamente 5 ações concretas, ordenadas por urgência (1 a 5), específicas para serem executadas sem interpretação adicional.

    --- DADOS DA SESSÃO ATUAL ---
    {json.dumps(inspections_data, indent=2, ensure_ascii=False)}
    
    --- REGRAS DISPARADAS ---
    {json.dumps(triggered_rules, indent=2, ensure_ascii=False)}
    """

    print("⏳ A gerar o relatório final com o Gemini...")
    
    try:
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(temperature=0.2) # Um pouco de criatividade para o texto fluir melhor
        )
        report_text = response.text.strip()
        
        # Criar a pasta de outputs se não existir
        os.makedirs("reports", exist_ok=True)
        
        # Guardar em ficheiro com a data/hora atual
        filename = f"reports/inspection_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(report_text)
            
        print(f"✅ Relatório Markdown guardado com sucesso em: {filename}")
        return report_text

    except Exception as e:
        print(f"❌ Erro ao gerar relatório: {e}")
        return None

if __name__ == "__main__":
    # Teste Rápido com Dados Falsos
    fake_inspections = [
        {
            "zone_id": "Z_S1", 
            "overall_status": "critical", 
            "shelf_fill_rate": 0.40,
            "issues": [{"type": "empty_shelf", "severity": "high", "description": "Rutura de stock severa na secção de laticínios."}]
        }
    ]
    fake_history = "A zona Z_S1 já tinha apresentado fill rate abaixo de 50% na passada terça-feira (INS_1234)."
    fake_rules = [{"rule_id": "RULE_001", "action": "Notificação SMS ao gerente de loja por rutura de stock."}]
    
    print("\n--- A TESTAR GERAÇÃO DE RELATÓRIO ---")
    resultado = generate_markdown_report(fake_inspections, fake_history, fake_rules)
    print("\n" + resultado)