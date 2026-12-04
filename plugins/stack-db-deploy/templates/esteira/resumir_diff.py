#!/usr/bin/env python3
"""Resume o relatório de diferença do deploy de banco em Markdown e aponta perda de dados.

Entradas:
  --motor sqlserver  --relatorio deployreport.xml  (sqlpackage /Action:DeployReport)
  --motor postgres   --relatorio plan.json         (pgschema plan --output-json)

Perda de dados possível:
  sqlserver: todo alerta DataIssue do DeployReport e todo Drop de tabela.
  postgres:  DROP TABLE/COLUMN (inclusive "DROP TABLE … CASCADE", que o pgschema não marca) e mudança de tipo de coluna.

Opções:
  --banco X            nome no título e no marcador do comentário (<!-- db-deploy:X -->)
  --titulo TEXTO       título da seção (padrão: "Prévia do deploy")
  --saida ARQ          grava o Markdown (também vai para a saída padrão)
  --bloquear-perda     sai com 3 se houver perda de dados possível
  --exigir-vazio       sai com 4 se houver qualquer operação (prova de convergência/idempotência)
Saída: 0 ok, 1 erro de leitura, 3 perda bloqueada, 4 operações quando se exigia vazio.
"""
import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET

NS = "{http://schemas.microsoft.com/sqlserver/dac/DeployReport/2012/02}"
TIPO_PG = re.compile(r"\bALTER\s+COLUMN\s+\S+\s+(?:SET\s+DATA\s+)?TYPE\b", re.I)
DROP_PG = re.compile(r"^\s*(?:ALTER\s+TABLE\s+\S+\s+)?DROP\s+(?:TABLE|COLUMN)\b", re.I)


def ler_sqlserver(caminho):
    raiz = ET.parse(caminho).getroot()
    alertas = {}
    perdas = []
    for alerta in raiz.iter(NS + "Alert"):
        for issue in alerta.iter(NS + "Issue"):
            alertas[issue.get("Id")] = issue.get("Value", "")
            if alerta.get("Name") == "DataIssue":
                perdas.append(issue.get("Value", ""))
    ops = []
    for op in raiz.iter(NS + "Operation"):
        for item in op.findall(NS + "Item"):
            ops.append((op.get("Name", ""), item.get("Type", ""), item.get("Value", "")))
            if op.get("Name") == "Drop" and item.get("Type") == "SqlTable":
                perdas.append(f"Tabela {item.get('Value')} removida.")
    return ops, perdas


def ler_postgres(caminho):
    with open(caminho, encoding="utf-8") as f:
        plano = json.load(f)
    ops, perdas = [], []
    for grupo in plano.get("groups") or []:
        for passo in grupo.get("steps") or []:
            sql = passo.get("sql", "")
            ops.append((passo.get("operation", ""), passo.get("type", ""), passo.get("path", "")))
            if DROP_PG.search(sql) or (passo.get("operation") == "drop" and passo.get("type") in ("table", "table.column")):
                perdas.append(f"{passo.get('path')}: `{sql.splitlines()[0].strip()}`")
            elif TIPO_PG.search(sql):
                perdas.append(f"{passo.get('path')}: mudança de tipo — `{sql.splitlines()[0].strip()}`")
    return ops, perdas


def markdown(motor, banco, titulo, ops, perdas):
    linhas = [f"<!-- db-deploy:{banco} -->", f"### {titulo}: `{banco}` ({motor})", ""]
    if not ops:
        linhas.append("Nenhuma operação: o banco já está igual ao Git.")
        return "\n".join(linhas) + "\n"
    linhas.append(f"**{len(ops)} operação(ões).**")
    if perdas:
        linhas += ["", f"> ⚠️ **Perda de dados possível ({len(perdas)})** — o deploy fica bloqueado até a liberação aprovada:"]
        linhas += [f"> - {p}" for p in perdas]
    linhas += ["", "| Operação | Tipo | Objeto |", "| --- | --- | --- |"]
    linhas += [f"| {o} | {t} | `{v}` |" for o, t, v in ops]
    return "\n".join(linhas) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--motor", required=True, choices=("sqlserver", "postgres"))
    ap.add_argument("--relatorio", required=True)
    ap.add_argument("--banco", default="banco")
    ap.add_argument("--titulo", default="Prévia do deploy")
    ap.add_argument("--saida")
    ap.add_argument("--bloquear-perda", action="store_true")
    ap.add_argument("--exigir-vazio", action="store_true")
    a = ap.parse_args(argv)
    try:
        ops, perdas = (ler_sqlserver if a.motor == "sqlserver" else ler_postgres)(a.relatorio)
    except (OSError, ET.ParseError, ValueError) as e:
        print(f"resumir_diff: não consegui ler {a.relatorio}: {e}", file=sys.stderr)
        return 1
    texto = markdown(a.motor, a.banco, a.titulo, ops, perdas)
    sys.stdout.write(texto)
    if a.saida:
        with open(a.saida, "w", encoding="utf-8", newline="\n") as f:
            f.write(texto)
    if a.exigir_vazio and ops:
        print(f"resumir_diff: esperava nenhuma operação e há {len(ops)}.", file=sys.stderr)
        return 4
    if a.bloquear_perda and perdas:
        print("resumir_diff: perda de dados possível e a liberação não foi aprovada.", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
