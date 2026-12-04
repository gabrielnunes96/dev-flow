#!/usr/bin/env python3
"""Publica (ou atualiza) no PR do GitHub o resumo do deploy de banco — um comentário por banco.

Procura o comentário do PR que contém o marcador da primeira linha do arquivo
(<!-- db-deploy:<banco> -->, gerado por resumir_diff.py) e troca o texto; sem comentário, cria um.

Uso no workflow (o token só vai por variável de ambiente, nunca em argumento ou log):
  permissions: { pull-requests: write }
  env: { GITHUB_TOKEN: ${{ github.token }}, PR_NUMERO: ${{ github.event.pull_request.number }} }
  python3 -I comentar_pr.py --arquivo relatorio/resumo.md
Lê GITHUB_API_URL e GITHUB_REPOSITORY (o runner já exporta). Sem PR_NUMERO: não faz nada.
Saída: 0 ok ou nada a fazer, 1 erro da API, 2 configuração.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

POR_PAGINA = 100
MAX_PAGINAS = 30


def chamar(metodo, url, token, corpo=None):
    dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
    req = urllib.request.Request(url, data=dados, method=metodo)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8") or "null")


def publicar(api, repo, pr, token, texto, marcador):
    base = f"{api}/repos/{repo}/issues"
    for pagina in range(1, MAX_PAGINAS + 1):
        comentarios = chamar("GET", f"{base}/{pr}/comments?per_page={POR_PAGINA}&page={pagina}", token) or []
        for c in comentarios:
            if marcador in (c.get("body") or ""):
                chamar("PATCH", f"{base}/comments/{c['id']}", token, {"body": texto})
                return f"atualizado (comentário {c['id']})"
        if len(comentarios) < POR_PAGINA:
            break
    novo = chamar("POST", f"{base}/{pr}/comments", token, {"body": texto}) or {}
    return f"criado (comentário {novo.get('id')})"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--arquivo", required=True)
    a = ap.parse_args(argv)
    pr = os.environ.get("PR_NUMERO", "").strip()
    if not pr:
        print("comentar_pr: não é execução de PR; nada a fazer.")
        return 0
    if not pr.isdigit():
        print("comentar_pr: PR_NUMERO inválido", file=sys.stderr)
        return 2
    faltando = [v for v in ("GITHUB_TOKEN", "GITHUB_REPOSITORY") if not os.environ.get(v)]
    if faltando:
        print(f"comentar_pr: faltam variáveis: {', '.join(faltando)} (mapeie GITHUB_TOKEN no env do passo)", file=sys.stderr)
        return 2
    try:
        with open(a.arquivo, encoding="utf-8") as f:
            texto = f.read()
    except OSError as e:
        print(f"comentar_pr: {e}", file=sys.stderr)
        return 2
    marcador = texto.splitlines()[0].strip() if texto.strip() else ""
    if not (marcador.startswith("<!-- db-deploy:") and marcador.endswith("-->")):
        print("comentar_pr: a primeira linha do arquivo precisa ser o marcador <!-- db-deploy:<banco> -->", file=sys.stderr)
        return 2
    api = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
    repo = "/".join(urllib.parse.quote(p, safe="") for p in os.environ["GITHUB_REPOSITORY"].split("/", 1))
    try:
        print(f"comentar_pr: {publicar(api, repo, pr, os.environ['GITHUB_TOKEN'], texto, marcador)}")
    except (urllib.error.URLError, ValueError, KeyError, TypeError) as e:
        motivo = f"HTTP {e.code}" if isinstance(e, urllib.error.HTTPError) else type(e).__name__
        print(f"comentar_pr: falha na API do GitHub ({motivo}); confira permissions: pull-requests: write.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
