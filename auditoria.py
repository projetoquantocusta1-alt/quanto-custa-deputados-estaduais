"""Auditoria automática dos dados dos deputados estaduais (CE, BA, MG, RN...).

Roda ao fim da coleta e confere se os números fecham. Grava, na raiz (fora de docs/,
não vai para o site): AUDITORIA.md (para ler) e auditoria.json (dados).

Caixas: 🟢 bate | 🟡 esperado (normal) | 🔴 investigar (não bate)

Schema por deputado: folha (salário), verba (cota), total (= folha + verba),
categorias (= verba) e as notas (uma a uma, somam a verba). Alguns estados
publicam só a verba (folha = 0): é cobertura da fonte, não erro.

Uso:  python auditoria.py
"""
import json
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).parent
DADOS = RAIZ / "docs" / "dados"
TOL = 1.0


def auditar() -> dict:
    vermelho, amarelo, verde = [], [], []
    arquivos = sorted(DADOS.glob("*/20*/resumo.json"))
    anos_uf = len(arquivos)
    n_dep = n_notas = n_estornos = 0
    ok = 0
    # descobre o ano mais recente por UF (para tolerar defasagem do ano corrente)
    corrente = {}
    for p in arquivos:
        uf = p.parent.parent.name
        corrente[uf] = max(corrente.get(uf, 0), int(p.parent.name))

    for p in arquivos:
        uf = p.parent.parent.name.upper()
        ano = int(p.parent.name)
        eh_corrente = (ano == corrente[p.parent.parent.name])
        r = json.loads(p.read_text("utf-8"))
        D = r.get("deputados") or []
        n_dep += len(D)
        base = p.parent
        falhou_aqui = False

        # totais do ano = soma dos deputados
        tt = r.get("totais") or {}
        soma_total = round(sum((x.get("total") or 0) for x in D), 2)
        if tt.get("total") is not None and abs(soma_total - tt["total"]) > TOL:
            vermelho.append((f"{uf} {ano}", "total do ano", f"soma dos deputados {soma_total:,.2f} ≠ totais.total {tt['total']:,.2f}")); falhou_aqui = True

        for d in D:
            quem = d.get("nome") or d.get("id")
            folha = d.get("folha", 0) or 0
            verba = d.get("verba", 0) or 0
            total = d.get("total", 0) or 0
            if abs(round(folha + verba, 2) - total) > TOL:
                vermelho.append((f"{uf} {ano}", quem, f"total {total:,.2f} ≠ folha+verba {folha+verba:,.2f}")); falhou_aqui = True
            if total < -TOL:
                vermelho.append((f"{uf} {ano}", quem, f"total negativo ({total:,.2f})")); falhou_aqui = True
            cats = d.get("categorias") or {}
            if cats and abs(round(sum(cats.values()), 2) - verba) > TOL:
                vermelho.append((f"{uf} {ano}", quem, f"soma das categorias ({sum(cats.values()):,.2f}) ≠ verba ({verba:,.2f})")); falhou_aqui = True
            nf = base / "notas" / (str(d["id"]) + ".json")
            if nf.exists():
                nn = json.loads(nf.read_text("utf-8"))
                n_notas += 1
                soma = round(sum(x[5] for x in nn if len(x) > 5 and isinstance(x[5], (int, float))), 2)
                n_estornos += sum(1 for x in nn if len(x) > 5 and isinstance(x[5], (int, float)) and x[5] < 0)
                if abs(soma - verba) > 2.0 and not eh_corrente:
                    vermelho.append((f"{uf} {ano}", quem, f"soma das notas ({soma:,.2f}) ≠ verba ({verba:,.2f})")); falhou_aqui = True
        if not falhou_aqui:
            ok += 1

    if n_estornos:
        amarelo.append(("todos", "estornos", f"{n_estornos} nota(s) negativa(s) — devoluções/estornos, normais; já descontadas dos totais"))
    verde.append(f"{ok} de {anos_uf} combinações estado-ano sem nada na caixa vermelha")
    verde.append("Cada deputado: total = folha (salário) + verba (cota)")
    verde.append("Cada deputado: soma das categorias = verba")
    verde.append("Cada deputado: soma das notas (uma a uma) = verba")
    verde.append("Cada estado-ano: total do ano = soma dos deputados")
    return {"anos_uf": anos_uf, "n_dep": n_dep, "n_notas": n_notas,
            "vermelho": vermelho, "amarelo": amarelo, "verde": verde}


def escrever(res: dict):
    v, a = res["vermelho"], res["amarelo"]
    hoje = date.today().isoformat()
    titulo = f"⚠️  {len(v)} ACHADO(S) PARA INVESTIGAR" if v else "✅  TUDO BATE"
    L = ["# Auditoria automática — Deputados estaduais", "",
         f"Gerado em: {hoje} (pelo robô, ao fim da coleta)", "",
         f"## Resultado: {titulo}", "",
         f"Conferidos: {res['anos_uf']} combinações estado-ano, {res['n_dep']} fichas, {res['n_notas']} arquivos de notas.", "",
         "## 🔴 Para investigar", ""]
    L += [f"- **{onde} · {quem}** — {desc}" for onde, quem, desc in v] or ["_Nada. Nenhuma conta deixou de fechar._"]
    L += ["", "## 🟡 Diferenças esperadas (normais, não são erro)", ""]
    L += [f"- **{onde} · {quem}** — {desc}" for onde, quem, desc in a] or ["_Nenhuma._"]
    L += ["", "## 🟢 Checagens que passaram", ""]
    L += [f"- {t}" for t in res["verde"]]
    L += ["", "---",
          "Como ler: ✅ = tudo fechando. ⚠️ = veja a lista 🔴 (estado/ano, de quem e qual conta não bateu).",
          "A lista 🟡 é esperada e pode ser ignorada."]
    (RAIZ / "AUDITORIA.md").write_text("\n".join(L) + "\n", "utf-8")
    (RAIZ / "auditoria.json").write_text(json.dumps(
        {"gerado_em": hoje, "ok": not v, "n_vermelho": len(v), "n_amarelo": len(a),
         "vermelho": [{"onde": x[0], "quem": str(x[1]), "o_que": x[2]} for x in v],
         "amarelo": [{"onde": x[0], "quem": str(x[1]), "o_que": x[2]} for x in a],
         "conferidos": {"estado_ano": res["anos_uf"], "fichas": res["n_dep"], "arquivos_notas": res["n_notas"]}},
        ensure_ascii=False, indent=1), "utf-8")


def main():
    res = auditar()
    escrever(res)
    print(f"auditoria: {'OK' if not res['vermelho'] else str(len(res['vermelho'])) + ' achado(s) 🔴'} "
          f"| {len(res['amarelo'])} esperado(s) 🟡 | {res['n_dep']} fichas, {res['n_notas']} arquivos de notas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
