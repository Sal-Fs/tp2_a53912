import os
import chromadb
from sentence_transformers import SentenceTransformer

# 1. Inicializar cliente ChromaDB (Persistente em disco conforme exigido)
db_path = os.path.join(os.getcwd(), "vectorstore")
client = chromadb.PersistentClient(path=db_path)

# 2. Inicializar o modelo de embeddings (Suporta português, gratuito e local)
print("⏳ A carregar modelo de embeddings (pode demorar uns segundos na 1ª execução)...")
embedding_model = SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')

# 3. Criar ou ligar à coleção de memória
collection = client.get_or_create_collection(name="inspections_memory")

def generate_rich_summary(inspection_data):
    """
    Gera um texto rico a partir do JSON (Estratégia de Chunking Híbrida).
    Isto é o que será efetivamente convertido em vetores.
    """
    zone = inspection_data.get("zone_id", "Desconhecida")
    timestamp = inspection_data.get("timestamp", "Desconhecido")
    fill_rate = int(inspection_data.get("shelf_fill_rate", 0) * 100)
    
    issues = inspection_data.get("issues", [])
    if not issues:
        return f"Inspeção na zona {zone} em {timestamp}. Taxa de preenchimento de {fill_rate}%. Nenhum problema detetado. Estado geral: OK."
        
    issue_texts = []
    for i in issues:
        issue_texts.append(f"{i.get('type', 'anomalia')} ({i.get('severity', 'baixa')} urgência) localizado em: {i.get('location', 'local não definido')}. Detalhes: {i.get('description', '')}")
        
    issues_str = "; ".join(issue_texts)
    return f"Inspeção na zona {zone} em {timestamp}. Taxa de preenchimento de {fill_rate}%. Problemas encontrados: {issues_str}"

def index_inspection(inspection_data):
    """Guarda a inspeção na base de dados vetorial."""
    inspection_id = inspection_data["inspection_id"]
    
    # Gerar o documento de texto
    summary = generate_rich_summary(inspection_data)
    
    # Metadados estruturados para permitir filtragem futura
    metadata = {
        "zone_id": inspection_data.get("zone_id", ""),
        "timestamp": inspection_data.get("timestamp", ""),
        "overall_status": inspection_data.get("overall_status", "")
    }
    
    # Converter o texto em números (Embeddings)
    vector = embedding_model.encode(summary).tolist()
    
    # Guardar no disco
    collection.upsert(
        ids=[inspection_id],
        embeddings=[vector],
        documents=[summary],
        metadatas=[metadata]
    )
    print(f"✅ Inspeção {inspection_id} guardada na memória!")

def query_memory(query_text, n_results=3):
    """Pesquisa inspeções passadas relevantes."""
    query_vector = embedding_model.encode(query_text).tolist()
    
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=n_results
    )
    return results

if __name__ == "__main__":
    # Teste para verificar se o ChromaDB grava e lê corretamente
    fake_json = {
        "inspection_id": "INS_TESTE_999",
        "timestamp": "2026-06-11T22:30:00Z",
        "zone_id": "Z_S1",
        "overall_status": "warning",
        "shelf_fill_rate": 0.50,
        "issues": [
            {
                "type": "wrong_product", 
                "severity": "medium", 
                "location": "prateleira do meio", 
                "description": "Pacote de bolachas na secção dos detergentes."
            }
        ]
    }
    
    print("\n--- A TESTAR INDEXAÇÃO ---")
    index_inspection(fake_json)
    
    print("\n--- A TESTAR RECUPERAÇÃO SEMÂNTICA ---")
    pergunta = "Houve alguma falha de planograma na zona Z_S1?"
    print(f"Procurar por: '{pergunta}'")
    
    respostas = query_memory(pergunta, n_results=1)
    print("\nFragmento recuperado da memória:")
    print(respostas['documents'][0])