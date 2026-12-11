"""Santa Catarina (ALESC) — verba de gabinete pelo CSV anual de dados abertos.

A ALESC publica, em dados abertos, um CSV por ano com a verba de gabinete nota a nota:
colunas Verba (categoria), Descrição, Conta (o gabinete do deputado), Favorecido (fornecedor,
sem CNPJ), Trecho (viagens), Data de Referência e Valor (formato brasileiro). Cobre 2011 em diante.
Não há folha de pagamento nominal nem CNPJ dos fornecedores nesse arquivo.
"""
import csv
import io
import re

import config
from coletor import http
from coletor.alece import norm, valor_br


def baixar_ano(ano: int) -> str:
    """CSV da verba de gabinete do ano (texto já decodificado)."""
    r = http.get(config.ALESC["csv"].format(ano=ano), timeout=180)
    return r.content.decode("utf-8-sig", "replace")


def _mes(data: str):
    """'dd/mm/aaaa' -> (ano, mes); None se não der para ler."""
    p = (data or "").strip().split("/")
    if len(p) == 3 and p[1].isdigit() and p[2].isdigit():
        return int(p[2]), int(p[1])
    return None


def linhas_do_ano(texto: str, ano: int | None = None) -> list[dict]:
    """Lê o CSV (separador ';') e devolve uma linha por lançamento, já com valor em número e mês separado.
    Se 'ano' for dado, descarta linhas com data de outro ano (o arquivo é anual; evita contagem dupla)."""
    out = []
    for ln in csv.reader(io.StringIO(texto.lstrip("﻿")), delimiter=";"):
        if len(ln) < 7 or ln[0].strip().lstrip("﻿").lower() == "verba":
            continue
        verba, desc, conta, fav, trecho, data, valor = (c.strip() for c in ln[:7])
        am = _mes(data)
        try:
            v = valor_br(valor)
        except ValueError:
            continue
        if not conta or am is None or v == 0.0:
            continue
        if ano is not None and am[0] != ano:
            continue
        out.append({"verba": verba, "descricao": desc, "conta": conta, "favorecido": fav,
                    "trecho": trecho, "ano": am[0], "mes": am[1], "valor": round(v, 2)})
    return out


def categoria(verba: str) -> str:
    """Nome curto e legível da categoria (coluna Verba). Colapsa espaços: norm() não junta espaços repetidos
    (ex.: 'CORRESPONDÊNCIA / TELEGRAMA' vira '...A   TELEGRAMA')."""
    chave = re.sub(r"\s+", " ", norm(verba)).strip()
    return config.CATEGORIAS_ALESC.get(chave, (verba or "Outros").title())
