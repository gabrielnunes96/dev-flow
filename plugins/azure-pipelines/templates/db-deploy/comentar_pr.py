#!/usr/bin/env python3
"""Publica (ou atualiza) no PR do Azure Repos o resumo do deploy de banco — um comentário por banco.

Procura a thread cujo primeiro comentário tem o marcador da primeira linha do arquivo
(<!-- db-deploy:<banco> -->, gerado por resumir_diff.py) e troca o texto; sem thread, cria uma
já fechada (informativa, não trava a política de "comentários resolvidos").

Uso no pipeline (o token só vai por variável de ambiente, nunca em argumento ou log):
  env: SYSTEM_ACCESSTOKEN: $(System.AccessToken)
  python3 -I comentar_pr.py --arquivo out/relatorio/resumo.md
Lê SYSTEM_COLLECTIONURI, SYSTEM_TEAMPROJECT, BUILD_REPOSITORY_ID e SYSTEM_PULLREQUEST_PULLREQUESTID
(o agente já exporta). Fora de PR: não faz nada.
A identidade "<projeto> Build Service" precisa de "Contribute to pull requests" no repositório.
Saída: 0 ok ou nada a fazer, 1 erro da API, 2 configuração.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "api-version=7.1"


def chamar(metodo, url, token, corpo=None):
    dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
    req = urllib.request.Request(url, data=dados, method=metodo)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8") or "{}")


def publicar(base, token, texto, marcador):
    threads = chamar("GET", f"{base}/threads?{API}", token).get("value") or []
    for t in threads:
        comentarios = t.get("comments") or []
        if t.get("isDeleted") or not comentarios:
            continue
        primeiro = comentarios[0]
        if marcador in (primeiro.get("content") or ""):
            chamar("PATCH", f"{base}/threads/{t['id']}/comments/{primeiro['id']}?{API}", token, {"content": texto})
            return f"atualizado (thread {t['id']})"
    nova = chamar("POST", f"{base}/threads?{API}", token,
                  {"comments": [{"parentCommentId": 0, "content": texto, "commentType": 1}], "status": "closed"})
    return f"criado (thread {nova.get('id')})"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--arquivo", required=True)
    a = ap.parse_args(argv)
    pr = os.environ.get("SYSTEM_PULLREQUEST_PULLREQUESTID", "").strip()
    if not pr:
        print("comentar_pr: não é build de PR; nada a fazer.")
        return 0
    faltando = [v for v in ("SYSTEM_ACCESSTOKEN", "SYSTEM_COLLECTIONURI", "SYSTEM_TEAMPROJECT", "BUILD_REPOSITORY_ID")
                if not os.environ.get(v)]
    if faltando:
        print(f"comentar_pr: faltam variáveis: {', '.join(faltando)} (mapeie SYSTEM_ACCESSTOKEN no env do passo)", file=sys.stderr)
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
    colecao = os.environ["SYSTEM_COLLECTIONURI"].rstrip("/")
    projeto = urllib.parse.quote(os.environ["SYSTEM_TEAMPROJECT"], safe="")
    repo = urllib.parse.quote(os.environ["BUILD_REPOSITORY_ID"], safe="")
    base = f"{colecao}/{projeto}/_apis/git/repositories/{repo}/pullRequests/{urllib.parse.quote(pr, safe='')}"
    try:
        print(f"comentar_pr: {publicar(base, os.environ['SYSTEM_ACCESSTOKEN'], texto, marcador)}")
    except (urllib.error.URLError, ValueError, KeyError) as e:
        motivo = f"HTTP {e.code}" if isinstance(e, urllib.error.HTTPError) else type(e).__name__
        print(f"comentar_pr: falha na API do Azure DevOps ({motivo}); confira a permissão do Build Service.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
