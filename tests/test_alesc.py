import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from coletor import alesc  # noqa: E402

CSV = (
    '﻿Verba;Descrição;Conta;Favorecido;Trecho;"Data de Referência";Valor\n'
    'DIÁRIAS;"Diária estadual";"Ivan Naatz";"Hotel Central LTDA";"Fpolis-Lages";15/03/2023;"1.234,56"\n'
    'VEÍCULOS;"Locação";"Ana Paula da Silva (Paulinha)";"Auto Loc ME";;10/03/2023;"2.000,00"\n'
    'ALMOXARIFADO;"Jornais e Revistas";"Delegado Egidio";;;16/08/2023;"733,00"\n'
    'REEMBOLSOS;"Combustível";"Ivan Naatz";"Posto X";;20/04/2023;"-"\n'          # valor vazio: descarta
    'VEÍCULOS;"Locação";"Ivan Naatz";"Auto";;01/01/2022;"999,00"\n'               # ano diferente: descarta
    'PASSAGENS;"";"";"";;;\n'                                                     # conta vazia: descarta
)


def test_linhas_do_ano_filtra_e_converte():
    linhas = alesc.linhas_do_ano(CSV, 2023)
    assert len(linhas) == 3  # descarta valor "-", ano 2022 e conta vazia
    primeira = linhas[0]
    assert primeira["conta"] == "Ivan Naatz"
    assert primeira["ano"] == 2023 and primeira["mes"] == 3
    assert primeira["valor"] == 1234.56
    assert primeira["favorecido"] == "Hotel Central LTDA"


def test_categoria_mapeia_as_doze():
    assert alesc.categoria("DIÁRIAS") == "Diárias"
    assert alesc.categoria("VEÍCULOS") == "Locação de veículos"
    assert alesc.categoria("CORRESPONDÊNCIA / TELEGRAMA") == "Correspondência"
    assert alesc.categoria("ASSINATURA DE TV A CABO") == "Assinatura de TV a cabo"
    assert alesc.categoria("INSCRIÇÃO") == "Inscrições (cursos e eventos)"
    # categoria desconhecida: título legível, sem quebrar
    assert alesc.categoria("ALGO NOVO") == "Algo Novo"
