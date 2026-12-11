"""Estudo (somente leitura) do CSV da verba de gabinete da ALESC, para desenhar o coletor.
Baixa um ou mais anos e imprime: contas distintas (deputados?), categorias (Verba), uso de Favorecido,
intervalo de datas e total. Não grava nada.
Uso: python estuda_sc.py [ano ...]   (padrão: 2026 e 2023)
"""
import csv
import io
import socket
import sys
from collections import defaultdict

import requests
import urllib3.util.connection as _conn

_conn.allowed_gai_family = lambda: socket.AF_INET
UA = "ProjetoQuantoCusta/1.0 (painel de transparencia com dados abertos)"
BASE = "https://transparencia.alesc.sc.gov.br/gabinetes-parlamentares/csv/{ano}"


def num(s):
    s = (s or "").strip()
    if not s:
        return 0.0
    return float(s.replace(".", "").replace(",", "."))


def estudar(ano):
    print("\n" + "=" * 70)
    print("ANO", ano)
    r = requests.get(BASE.format(ano=ano), headers={"User-Agent": UA}, timeout=120)
    print("status", r.status_code, "| bytes", len(r.content), "| ct", r.headers.get("content-type"))
    if r.status_code != 200:
        return
    texto = r.content.decode("utf-8-sig")
    linhas = list(csv.reader(io.StringIO(texto), delimiter=";"))
    cab = linhas[0]
    print("cabeçalho:", cab)
    print("linhas:", len(linhas) - 1)
    contas = defaultdict(float)
    verbas = defaultdict(float)
    com_fav = sem_fav = 0
    datas = set()
    total = 0.0
    for ln in linhas[1:]:
        if len(ln) < 7:
            continue
        verba, desc, conta, fav, trecho, data, valor = ln[:7]
        v = num(valor)
        total += v
        contas[conta.strip()] += v
        verbas[verba.strip()] += v
        if fav.strip():
            com_fav += 1
        else:
            sem_fav += 1
        if data.strip():
            datas.add(data.strip()[3:])  # MM/AAAA
    print(f"TOTAL R$ {total:,.2f}")
    print(f"contas distintas: {len(contas)}")
    for c, v in sorted(contas.items(), key=lambda kv: -kv[1]):
        print(f"   {v:14,.2f}  {c}")
    print(f"categorias (Verba): {len(verbas)}")
    for c, v in sorted(verbas.items(), key=lambda kv: -kv[1]):
        print(f"   {v:14,.2f}  {c}")
    print(f"com Favorecido: {com_fav} | sem Favorecido: {sem_fav}")
    print("meses (MM/AAAA):", sorted(datas))


if __name__ == "__main__":
    anos = sys.argv[1:] or ["2026", "2023"]
    for a in anos:
        try:
            estudar(a)
        except Exception as e:  # noqa: BLE001
            print("ERRO", a, type(e).__name__, str(e)[:200])
