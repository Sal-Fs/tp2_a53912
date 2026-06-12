import os
import cmd
import shlex
from pathlib import Path

from shelf_inspector import analyze_shelf
from rule_engine import parse_rule
from rag_memory import index_inspection, query_memory
from report_generator import generate_markdown_report

class RetailVisionCLI(cmd.Cmd):
    intro = 'Bem-vindo ao Retail Vision Intelligence System. Escreva help ou ? para listar os comandos.\n'
    prompt = '> '
    
    def __init__(self):
        super().__init__()
        self.historico_sessao = []
        self.regras_ativas = []
        
    def do_inspect(self, arg):
        """Modo de inspeção: inspect Z_S3 --image shelf_photo.jpg"""
        args = shlex.split(arg)
        if len(args) >= 3 and args[1] == '--image':
            zona = args[0]
            imagem_path = args[2]
            if not Path(imagem_path).exists():
                print(f"❌ Imagem não encontrada: {imagem_path}")
                return
            resultado = analyze_shelf(imagem_path, zone_id=zona, prompt_strategy="A")
            if resultado:
                self.historico_sessao.append(resultado)
                index_inspection(resultado)
                print(f"\n✅ Inspeção concluída e guardada na memória! Estado: {resultado.get('overall_status')}, Fill Rate: {resultado.get('shelf_fill_rate')}")
        elif len(args) >= 3 and args[0] == 'all' and args[1] == '--images-dir':
            img_dir = args[2]
            if not Path(img_dir).exists():
                print(f"❌ Pasta não encontrada: {img_dir}")
                return
            for img_path in Path(img_dir).glob('*.jpg'):
                print(f"\nA inspecionar: {img_path}")
                resultado = analyze_shelf(str(img_path), prompt_strategy="A")
                if resultado:
                    self.historico_sessao.append(resultado)
                    index_inspection(resultado)
        else:
            print("❌ Argumentos inválidos. Exemplo: inspect Z_S3 --image shelf_photo.jpg")

    def do_add(self, arg):
        """Modo de definição de regras: add rule "Avisa-me..." """
        if arg.startswith("rule "):
            texto_regra = arg[5:].strip('"\'')
            regra_json = parse_rule(texto_regra)
            if regra_json:
                if regra_json.get("validation", {}).get("is_valid"):
                    self.regras_ativas.append(regra_json)
                    print("\n✅ Regra validada e ativada com sucesso!")
                else:
                    print("\n⚠️ AVISO: A regra foi considerada ambígua:")
                    for amb in regra_json.get("validation", {}).get("ambiguities", []):
                        print(f" - {amb}")
        else:
            print("❌ Comando inválido. Ex: add rule \"sua regra aqui\"")
            
    def do_list(self, arg):
        """Modo de definição de regras: list rules"""
        if arg == "rules":
            if not self.regras_ativas:
                print("Nenhuma regra ativa.")
            for i, r in enumerate(self.regras_ativas):
                print(f"[{i}] {r.get('rule_id')}: {r.get('description')}")

    def do_history(self, arg):
        """Modo de consulta histórica: history "quais as zonas..." """
        pergunta = arg.strip('"\'')
        if not pergunta:
            print("❌ Forneça uma pergunta. Ex: history \"quais as zonas com problemas?\"")
            return
        resultados = query_memory(pergunta)
        print("\nResultados encontrados:")
        if resultados['documents'] and resultados['documents'][0]:
            for doc in resultados['documents'][0]:
                print(f" - {doc}")
        else:
            print("Sem resultados.")

    def do_report(self, arg):
        """Modo de relatório: report --session today"""
        args = shlex.split(arg)
        if len(args) >= 2 and args[0] == '--session' and args[1] == 'today':
            if not self.historico_sessao:
                print("❌ Não fez nenhuma inspeção nesta sessão.")
                return
            generate_markdown_report(self.historico_sessao, historical_context="Sem contexto histórico.", triggered_rules=self.regras_ativas)
        else:
            print("❌ Comando não suportado nesta versão simples. Tente: report --session today")

    def do_exit(self, arg):
        """Sair do programa."""
        print("A encerrar...")
        return True
        
    def do_quit(self, arg):
        """Sair do programa."""
        return self.do_exit(arg)

if __name__ == '__main__':
    Path("cache").mkdir(exist_ok=True)
    Path("reports").mkdir(exist_ok=True)
    Path("vectorstore").mkdir(exist_ok=True)
    RetailVisionCLI().cmdloop()