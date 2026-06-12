import argparse
import json
import os
import time
from pathlib import Path

# Importar o teu inspetor de prateleiras
from src.shelf_inspector import analyze_shelf

def calcular_metricas(resultados_estrategia):
    """Calcula as métricas exigidas pelo guião comparando o output com o ground truth."""
    total_issues_esperados = 0
    issues_corretamente_detetados = 0
    falsos_positivos = 0
    severidades_corretas = 0
    json_validos = 0
    
    for item in resultados_estrategia:
        output = item["output"]
        esperado = item["esperado"]
        
        if output is not None:
            json_validos += 1
            
            # Extrair listas de problemas
            issues_gerados = [i.get("type") for i in output.get("issues", [])]
            issues_esperados = [i.get("type") for i in esperado.get("issues", [])]
            
            total_issues_esperados += len(issues_esperados)
            
            # Calcular Recall (Issue Detection Rate) e Falsos Positivos
            for issue in issues_gerados:
                if issue in issues_esperados:
                    issues_corretamente_detetados += 1
                else:
                    falsos_positivos += 1
                    
            # Calcular Severity Accuracy
            for idx, issue_esperado in enumerate(esperado.get("issues", [])):
                if idx < len(output.get("issues", [])):
                    if issue_esperado.get("severity") == output["issues"][idx].get("severity"):
                        severidades_corretas += 1

    # Matemática segura para prevenir divisões por zero em prateleiras perfeitas
    safe_total = max(1, total_issues_esperados)
    safe_gerados = max(1, (issues_corretamente_detetados + falsos_positivos))
    total_imagens = max(1, len(resultados_estrategia))

    return {
        "JSON_Parse_Rate_pct": round((json_validos / total_imagens) * 100, 2),
        "Issue_Detection_Rate_pct": round((issues_corretamente_detetados / safe_total) * 100, 2),
        "False_Positive_Rate_pct": round((falsos_positivos / safe_gerados) * 100, 2),
        "Severity_Accuracy_pct": round((severidades_corretas / safe_total) * 100, 2)
    }

def run_evaluation(images_dir, output_file):
    print(f"⏳ A carregar Ground Truth...")
    try:
        with open('ground_truth.json', 'r', encoding='utf-8') as f:
            ground_truth = json.load(f)
    except FileNotFoundError:
        print("❌ ERRO: Ficheiro 'ground_truth.json' não encontrado na raiz.")
        return

    resultados = {"A": [], "B": [], "C": []}
    metricas = {}

    print(f"🚀 A iniciar avaliação multimodelo nas {len(ground_truth)} imagens...")

    for image_path in Path(images_dir).glob('*.jpg'):
        # Normalizar caminhos para bater certo com o JSON no Windows
        img_str = str(image_path).replace("\\", "/") 
        
        if img_str not in ground_truth:
            continue
            
        print(f"\n📸 A processar: {img_str}")
        for strategy in ["A", "B", "C"]:
            print(f"   -> A executar Estratégia {strategy}...")
            
            # Chama a tua função principal (ela já usa cache se já tiver visto a imagem!)
            output_json = analyze_shelf(img_str, prompt_strategy=strategy) 
            
            resultados[strategy].append({
                "imagem": img_str,
                "output": output_json,
                "esperado": ground_truth[img_str]
            })
            time.sleep(2) # Pausa de segurança para não ultrapassar quota da API gratuita

    print("\n🧮 A calcular métricas finais...")
    for strategy in ["A", "B", "C"]:
        metricas[f"Estrategia_{strategy}"] = calcular_metricas(resultados[strategy])
        
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(metricas, f, indent=4, ensure_ascii=False)
        
    print(f"\n✅ Avaliação 100% concluída! Relatório guardado em: {output_file}")
    print("Abre esse ficheiro para veres que Estratégia ganhou para colocares no relatório IEEE.")

def llm_as_judge(query, generated_answer):
    import google.generativeai as genai
    model = genai.GenerativeModel('gemini-2.5-flash')
    prompt = f"""
    És um juiz objetivo e avaliador de sistemas RAG.
    Pergunta: {query}
    Resposta do Sistema: {generated_answer}
    Avalia se a resposta responde à pergunta e é suportada pelo contexto.
    Responde apenas com a nota de 1 a 5 e uma breve justificação.
    """
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"Erro ao avaliar: {e}"

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Harness de avaliação para o Retail Vision System")
    parser.add_argument('--images-dir', required=True, help="Pasta com as imagens de teste")
    parser.add_argument('--output', required=True, help="Ficheiro de destino do relatório JSON")
    args = parser.parse_args()
    
    run_evaluation(args.images_dir, args.output)