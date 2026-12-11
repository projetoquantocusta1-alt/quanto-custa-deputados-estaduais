"""Sonda de diagnóstico (somente leitura) para estudar portais de assembleias.

Roda no runner do GitHub Actions (que alcança os sites .gov.br, ao contrário do
ambiente de desenvolvimento). Para cada URL passada na linha de comando, imprime
status, tipo de conteúdo, tamanho e um resumo do corpo — JSON é resumido pela
estrutura; HTML tem título e links úteis (despesa/verba/csv/json/xml/api/...).

Uso:  python sonda.py <url> [<url> ...]
Não grava nada e não altera nenhum dado. Serve só para ler o log e desenhar o coletor.
"""
import json
import re
import socket
import sys

import requests
import urllib3.util.connection as _conn

# Mesmo truque do coletor: força IPv4 (runners do GitHub nem sempre têm rota IPv6).
_conn.allowed_gai_family = lambda: socket.AF_INET

UA = "ProjetoQuantoCusta/1.0 (painel de transparencia com dados abertos)"
PALAVRAS = re.compile(r"despesa|verba|gabinete|cota|csv|json|xml|api|download|dados.?abertos|parlamentar|deputad|transpar|indeniz|reembols|exerc[ií]cio|presta", re.I)


def resumo_json(obj, prof=0, limite=3):
    """Descreve a estrutura de um JSON sem despejar tudo."""
    pad = "  " * prof
    if isinstance(obj, dict):
        linhas = [f"{pad}{{ {len(obj)} chaves }}"]
        for k in list(obj.keys())[:12]:
            v = obj[k]
            t = type(v).__name__
            if isinstance(v, (dict, list)):
                linhas.append(f"{pad}  {k}: {t}")
                if prof < limite:
                    linhas.append(resumo_json(v, prof + 2, limite))
            else:
                vs = str(v)
                if len(vs) > 80:
                    vs = vs[:80] + "…"
                linhas.append(f"{pad}  {k}: {vs}")
        return "\n".join(linhas)
    if isinstance(obj, list):
        linhas = [f"{pad}[ lista de {len(obj)} ]"]
        if obj and prof < limite:
            linhas.append(resumo_json(obj[0], prof + 1, limite))
        return "\n".join(linhas)
    return f"{pad}{obj}"


def links_uteis(html, base):
    achados = []
    for m in re.finditer(r'href=["\']([^"\']+)["\']', html, re.I):
        href = m.group(1)
        if PALAVRAS.search(href):
            achados.append(href)
    # tira repetidos preservando a ordem
    vistos, out = set(), []
    for h in achados:
        if h not in vistos:
            vistos.add(h)
            out.append(h)
    return out[:40]


def sondar(url):
    print("\n" + "=" * 78)
    print("URL:", url)
    s = requests.Session()
    s.headers["User-Agent"] = UA
    s.headers["Accept"] = "application/json, text/html, */*"
    try:
        r = s.get(url, timeout=60, allow_redirects=True)
    except Exception as e:
        print("  ERRO:", type(e).__name__, str(e)[:300])
        return
    print("  status:", r.status_code, "| final:", r.url)
    ct = r.headers.get("content-type", "")
    print("  content-type:", ct, "| bytes:", len(r.content))
    corpo = r.text
    if "json" in ct or (corpo[:1] in "[{"):
        try:
            obj = r.json()
            print("  JSON:")
            print(resumo_json(obj))
            return
        except Exception:
            pass
    if "html" in ct or "<html" in corpo[:2000].lower():
        mt = re.search(r"<title[^>]*>(.*?)</title>", corpo, re.I | re.S)
        if mt:
            print("  título:", re.sub(r"\s+", " ", mt.group(1)).strip()[:160])
        uteis = links_uteis(corpo, r.url)
        if uteis:
            print("  links úteis:")
            for h in uteis:
                print("    -", h)
        else:
            print("  (nenhum link com palavra-chave)")
        return
    # outro tipo (csv, xml, zip...): mostra o começo
    amostra = corpo[:1200]
    print("  amostra:")
    print("   ", amostra.replace("\n", "\n    "))


if __name__ == "__main__":
    for u in sys.argv[1:]:
        sondar(u)
