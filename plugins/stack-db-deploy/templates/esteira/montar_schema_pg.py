#!/usr/bin/env python3
"""Monta o arquivo único de schema PostgreSQL (entrada do pgschema) a partir das pastas do projeto.

Concatena as subpastas de --pasta na ordem de dependência (--ordem), arquivos *.sql em ordem de nome,
e tira o prefixo do schema de literais nextval('<schema>.x'::regclass) — o pgschema aplica o schema
desejado num schema temporário e o prefixo fixo quebra o plano. Subpasta fora da ordem é erro (nada
é ignorado em silêncio).

Uso: python -I montar_schema_pg.py --pasta database/banco/schema --saida out/main.sql \
       [--ordem types,sequences,tables,functions,views,triggers] [--schema public]
Saída: 0 ok, 1 erro.
"""
import argparse
import os
import re
import sys

ORDEM_PADRAO = "types,sequences,tables,functions,views,triggers"


def montar(pasta, ordem, schema):
    if not os.path.isdir(pasta):
        raise ValueError(f"pasta não encontrada: {pasta}")
    subpastas = sorted(d for d in os.listdir(pasta) if os.path.isdir(os.path.join(pasta, d)))
    fora = [d for d in subpastas if d not in ordem]
    if fora:
        raise ValueError(f"subpasta fora da ordem ({','.join(ordem)}): {', '.join(fora)}")
    soltos = sorted(f for f in os.listdir(pasta) if f.endswith(".sql"))
    if soltos:
        raise ValueError(f"arquivo solto fora das subpastas: {', '.join(soltos)}")
    prefixo = re.compile(r"nextval\('\"?" + re.escape(schema) + r"\"?\.", re.I)
    partes, trocas, arquivos = [], 0, 0
    for sub in ordem:
        dir_sub = os.path.join(pasta, sub)
        if not os.path.isdir(dir_sub):
            continue
        for nome in sorted(f for f in os.listdir(dir_sub) if f.endswith(".sql")):
            with open(os.path.join(dir_sub, nome), encoding="utf-8-sig") as f:
                texto = f.read().replace("\r\n", "\n")
            texto, n = prefixo.subn("nextval('", texto)
            trocas += n
            arquivos += 1
            partes.append(f"-- {sub}/{nome}\n{texto.rstrip()}\n")
    if not arquivos:
        raise ValueError(f"nenhum .sql em {pasta}")
    return "\n".join(partes), arquivos, trocas


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pasta", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--ordem", default=ORDEM_PADRAO)
    ap.add_argument("--schema", default="public")
    a = ap.parse_args(argv)
    ordem = [o.strip() for o in a.ordem.split(",") if o.strip()]
    try:
        texto, arquivos, trocas = montar(a.pasta, ordem, a.schema)
    except ValueError as e:
        print(f"montar_schema_pg: {e}", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(a.saida)), exist_ok=True)
    with open(a.saida, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)
    print(f"montar_schema_pg: {arquivos} arquivo(s) → {a.saida}; prefixo de schema removido de {trocas} nextval")
    return 0


if __name__ == "__main__":
    sys.exit(main())
