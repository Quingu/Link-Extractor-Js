import requests
import re
import argparse
import sys
import urllib3
from colorama import Fore, Style, init

# Inicialização
init(autoreset=True)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Configurações Globais
USER_AGENT = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) BugBountyTool/2.0'

# Extensões para IGNORAR (Ruído)
IGNORED_EXTS = [
    '.png', '.jpg', '.jpeg', '.gif', '.svg', '.css', '.ico', '.woff', '.woff2', '.ttf'
]

def get_js_content(url):
    headers = {'User-Agent': USER_AGENT}
    try:
        r = requests.get(url, headers=headers, verify=False, timeout=10)
        if r.status_code == 200:
            return r.text
        else:
            print(f"{Fore.RED}[!] Erro {r.status_code} ao acessar: {url}")
            return None
    except Exception as e:
        print(f"{Fore.RED}[!] Falha na conexão com {url}: {str(e)[:50]}...")
        return None

def extract_from_content(content, url_source):
    results = {
        'endpoints': set(),
        'full_urls': set()
    }

    # REGEX 1: Caminhos relativos (começam com / e estão entre aspas)
    # Ex: "/api/v1/user", "/auth/login"
    paths = re.findall(r'["\'](\s?/[\w\-\./\?=&]+)["\']', content)

    # REGEX 2: URLs Completas (http/https)
    # Ex: "https://api.starbucks.com"
    urls = re.findall(r'(https?://[^\s"\'<>]+)', content)

    # Processar Caminhos
    for path in paths:
        path = path.strip()
        # Filtros de qualidade
        if len(path) > 2 and not any(path.lower().endswith(ext) for ext in IGNORED_EXTS):
            if "//" not in path: # Evita comentários ou protocolos quebrados
                results['endpoints'].add(path)

    # Processar URLs
    for full_url in urls:
        full_url = full_url.strip()
        # Remove a própria URL do JS se ela aparecer nele
        if full_url != url_source:
            results['full_urls'].add(full_url)

    return results

def main():
    parser = argparse.ArgumentParser(description="Extrator Genérico de Endpoints em arquivos JS")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("-u", "--url", help="URL única de um arquivo .js")
    group.add_argument("-l", "--list", help="Arquivo de texto contendo lista de URLs de .js")
    
    parser.add_argument("-o", "--output", help="Arquivo para salvar os resultados")
    parser.add_argument("-v", "--verbose", action="store_true", help="Mostra detalhes durante o processamento")
    
    args = parser.parse_args()

    # Monta a lista de alvos
    targets = []
    if args.url:
        targets.append(args.url)
    elif args.list:
        try:
            with open(args.list, 'r') as f:
                targets = [line.strip() for line in f if line.strip()]
        except FileNotFoundError:
            print(f"{Fore.RED}[!] Arquivo de lista não encontrado.")
            sys.exit(1)

    print(f"{Fore.CYAN}[*] Iniciando extração em {len(targets)} arquivos JS...")
    
    all_endpoints = set()
    all_urls = set()

    for target in targets:
        if args.verbose:
            print(f"{Fore.YELLOW}[>] Processando: {target}")
            
        content = get_js_content(target)
        if content:
            data = extract_from_content(content, target)
            
            # Adiciona aos resultados globais
            all_endpoints.update(data['endpoints'])
            all_urls.update(data['full_urls'])
            
            # Mostra prévia se for URL única
            if args.url:
                print(f"\n{Fore.GREEN}=== ENDPOINTS EM {target} ===")
                for ep in sorted(data['endpoints']):
                    print(f"{Fore.WHITE}{ep}")
                
                print(f"\n{Fore.BLUE}=== URLS COMPLETAS EM {target} ===")
                for u in sorted(data['full_urls']):
                    print(f"{Fore.CYAN}{u}")

    # Relatório Final (Resumido para listas grandes)
    if args.list:
        print(f"\n{Fore.GREEN}[+] Processamento concluído!")
        print(f"{Fore.WHITE}Total de Endpoints únicos encontrados: {len(all_endpoints)}")
        print(f"{Fore.WHITE}Total de URLs externas encontradas: {len(all_urls)}")

    # Salvar em arquivo
    if args.output:
        with open(args.output, 'w') as f:
            f.write("--- ENDPOINTS ---\n")
            for ep in sorted(all_endpoints):
                f.write(f"{ep}\n")
            f.write("\n--- EXTERNAL URLS ---\n")
            for u in sorted(all_urls):
                f.write(f"{u}\n")
        print(f"{Fore.YELLOW}[*] Resultados salvos em: {args.output}")

if __name__ == "__main__":
    main()
