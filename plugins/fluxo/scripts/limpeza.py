"""Limpeza do fim do fluxo: apaga o que o próprio fluxo gerou e lista o resto para o usuário decidir.

Uso: python -I limpeza.py listar    [--demanda S [--tarefa T]] [--ia] [--sessao-atual DIR] [--json]   não altera nada
     python -I limpeza.py registrar CAMINHO --demanda S [--tarefa T]   anota um temporário ANTES de criá-lo
     python -I limpeza.py aplicar   [--demanda S [--tarefa T]] [--ia] [--sessao-atual DIR] [--aprovar CAMINHO ...]
     python -I limpeza.py restos    [--base BRANCH]                    restos de depuração e sobras no diff

Classes: descartavel (aplicar apaga), duvida (só com --aprovar), protegido (nunca).
- Descartável: o que está em .claude/local/tmp/<demanda>/<tarefa>/, o que foi registrado e o que casa com
  limpeza.descartaveis do perfil. Temporário de outra demanda só depois de limpeza.dias_log dias (padrão 7).
- --tarefa limita ao que aquela tarefa criou. --ia inclui pastas de sessão de ferramentas de IA e worktrees de
  agentes, sempre como dúvida; --sessao-atual é a pasta temporária desta sessão, que nunca é oferecida.
- A exclusão é definitiva. Tudo é classificado de novo na hora de apagar; link simbólico sai como link.

Saída: 0 ok; 1 item recusado, falha ao apagar ou resto encontrado; 2 uso inválido ou sem perfil.
"""
import argparse
import datetime as dt
import fnmatch
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import perfil as perfil_mod  # noqa: E402

LOCAL = ".claude/local"
TMP = LOCAL + "/tmp"
REGISTRO = LOCAL + "/limpeza.jsonl"
DIA = 86400
CONFIG_HOST = (".git", ".claude", ".cursor", ".agents")
DESTAQUE = ("*.bak", "*.orig", "*.patch", "*.diff", "*env*", "*.pem", "*.key")
SOBRAS = ("*.log", "*.tmp", "*.bak", "*.orig", "*.rej", "*.swp", "*.pyc", ".DS_Store")
PASTAS_SOBRA = {"test-results", "playwright-report", "coverage", "htmlcov", ".nyc_output", "__pycache__"}
JS = (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte")
RESTOS = [
    (JS, r"\bconsole\.(?:log|debug)\(", "console.log/debug"),
    (JS, r"^\s*debugger\s*;?\s*$", "debugger"),
    (JS, r"\b(?:describe|it|test|context|suite)\.only\(|^\s*f(?:describe|it)\(", "teste marcado para rodar sozinho"),
    ((".py",), r"\bbreakpoint\(\)|\bi?pdb\.set_trace\(", "ponto de parada"),
    ((".py",), r"^\s*print\(\s*f?[\"'](?i:debug|teste|aqui|xxx)", "print de depuração"),
    ((".cs",), r"\bDebugger\.(?:Break|Launch)\(", "ponto de parada"),
    ((".java", ".kt"), r"\bSystem\.out\.print", "System.out.print"),
    ((".rs",), r"\bdbg!\(", "dbg!"),
    ((".rb",), r"\bbinding\.(?:pry|irb)\b", "ponto de parada"),
    ((".php",), r"\b(?:var_dump|dd)\(", "var_dump/dd"),
]

UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")


class Erro(Exception):
    pass


def _git(pasta, *args):
    """Saída do git, ou None se falhar (sem repositório, sem git)."""
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=pasta, capture_output=True,
                           text=True, encoding="utf-8", errors="surrogateescape")
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def regex_do_padrao(padrao):
    """Glob relativo à raiz: * e ? não atravessam pasta; ** atravessa."""
    saida, i = "", 0
    while i < len(padrao):
        if padrao.startswith("**/", i):
            saida, i = saida + "(?:.*/)?", i + 3
        elif padrao.startswith("**", i):
            saida, i = saida + ".*", i + 2
        else:
            c = padrao[i]
            saida, i = saida + {"*": "[^/]*", "?": "[^/]"}.get(c, re.escape(c)), i + 1
    return re.compile(saida + r"\Z")


def _sob(rel, base):
    return rel == base or rel.startswith(base + "/")


def _chave(rel):
    """Forma de comparar com o que é protegido: em disco que ignora maiúsculas, App.py e app.py são o mesmo arquivo."""
    return unicodedata.normalize("NFC", rel).casefold()


def _dentro(caminho, base):
    caminho, base = os.path.normcase(caminho), os.path.normcase(base)
    return caminho == base or caminho.startswith(base.rstrip(os.sep) + os.sep)


def _real(caminho):
    """Caminho absoluto com os pais resolvidos e o último nome intacto (o próprio item pode ser um link)."""
    caminho = os.path.abspath(caminho)
    return os.path.join(os.path.realpath(os.path.dirname(caminho)), os.path.basename(caminho))


def _eh_pasta(caminho):
    return os.path.isdir(caminho) and not os.path.islink(caminho)


def medir(caminho):
    """(bytes, última alteração, arquivos [(tamanho, caminho)]) sem seguir links."""
    info = os.lstat(caminho)
    if not _eh_pasta(caminho):
        return info.st_size, info.st_mtime, [(info.st_size, caminho)]
    total, novo, arquivos = 0, info.st_mtime, []
    for pasta, pastas, nomes in os.walk(caminho):
        for nome in pastas + nomes:
            arq = os.path.join(pasta, nome)
            try:
                i = os.lstat(arq)
            except OSError:
                continue
            novo = max(novo, i.st_mtime)
            if not stat.S_ISDIR(i.st_mode):
                total += i.st_size
                arquivos.append((i.st_size, arq))
    return total, novo, arquivos


def tamanho(n):
    for unidade in ("B", "KB", "MB"):
        if n < 1024:
            return f"{n:.0f} {unidade}"
        n /= 1024
    return f"{n:.1f} GB"


def apagar(caminho, manter=lambda arq: None):
    """Apaga arquivo, link ou árvore, deixando os arquivos em que manter(arq) é verdadeiro. → (bytes, problemas)."""
    liberado, problemas = 0, []

    def um(arq):
        nonlocal liberado
        if manter(arq):
            return
        try:
            info = os.lstat(arq)
            if os.name == "nt" and not stat.S_ISLNK(info.st_mode):
                os.chmod(arq, stat.S_IWRITE)  # no Windows, arquivo só de leitura não é apagado
            os.unlink(arq)
            liberado += info.st_size
        except OSError as e:
            problemas.append(f"{arq}: {e.strerror or e}")

    if not _eh_pasta(caminho):
        um(caminho)
        return liberado, problemas
    # Pasta sem escrita (cache de módulos do Go, por exemplo) impede apagar o que está dentro.
    def liberar(pasta):
        if not os.path.islink(pasta) and not os.access(pasta, os.R_OK | os.W_OK | os.X_OK):
            try:
                os.chmod(pasta, stat.S_IRWXU)
            except OSError:
                pass  # a falha aparece ao apagar

    liberar(caminho)
    for pasta, pastas, _ in os.walk(caminho):
        for p in pastas:
            liberar(os.path.join(pasta, p))
    for pasta, pastas, nomes in os.walk(caminho, topdown=False):
        for nome in nomes + [p for p in pastas if os.path.islink(os.path.join(pasta, p))]:
            um(os.path.join(pasta, nome))
        try:
            if not os.listdir(pasta):
                os.rmdir(pasta)
        except OSError as e:
            problemas.append(f"{pasta}: {e.strerror or e}")
    return liberado, problemas


class Projeto:
    def __init__(self, raiz, perfil, agora=None):
        self.raiz = os.path.realpath(raiz)
        self.perfil = perfil
        self.agora = agora or time.time()
        cfg = perfil.get("limpeza") or {}
        self.dias = cfg.get("dias_log", 7)
        self.descartaveis = [regex_do_padrao(p) for p in cfg.get("descartaveis") or []]
        self.manter = [regex_do_padrao(p) for p in cfg.get("manter") or []]
        versionados = _git(self.raiz, "ls-files", "-z")
        self.tem_git = versionados is not None
        self.versionados = set()  # arquivos versionados e as pastas que os contêm
        for v in filter(None, (versionados or "").split("\0")):
            partes = _chave(v).split("/")
            self.versionados.update("/".join(partes[:n]) for n in range(1, len(partes) + 1))
        self.fixos = self._fixos()
        self.registro = self._ler_registro()

    def _fixos(self):
        """{caminho relativo: motivo} do que o perfil protege."""
        obter = lambda campo: perfil_mod.obter(self.perfil, campo)  # noqa: E731
        itens = [(self.perfil.get("docs", "docs/demandas"), "pasta de especificações"), (REGISTRO, "registro da limpeza"),
                 (obter("validacao.dados"), "dados de validação"), (obter("validacao.token.arquivo"), "segredo"),
                 (obter("validacao.token.config"), "segredo"), (obter("validacao.token.script"), "script do projeto")]
        itens += [(a, "segredo") for a in obter("protecao.segredos.arquivos") or []]
        itens += [(d, "diretório proibido no perfil") for d in obter("protecao.diretorios_proibidos") or []]
        fixos = {}
        for caminho, motivo in itens:
            if caminho and not caminho.startswith("fluxo:"):
                rel = os.path.relpath(_real(os.path.join(self.raiz, caminho)), self.raiz).replace(os.sep, "/")
                fixos[rel] = motivo
        return fixos

    def abs(self, rel):
        return os.path.join(self.raiz, *rel.split("/"))

    def relativo(self, caminho):
        """Caminho relativo com '/', ou None se estiver fora do projeto (inclusive por link nos pais)."""
        real = _real(os.path.join(self.raiz, caminho))
        if not _dentro(real, self.raiz):
            return None
        return os.path.relpath(real, self.raiz).replace(os.sep, "/")

    # ---------- registro ----------

    def _ler_registro(self):
        itens = []
        try:
            with open(self.abs(REGISTRO), encoding="utf-8") as f:
                linhas = f.read().splitlines()
        except OSError:
            return itens
        for n, linha in enumerate(linhas, 1):
            try:
                item = json.loads(linha)
                if not isinstance(item["caminho"], str) or not isinstance(item["demanda"], str):
                    raise ValueError
                itens.append(item)
            except (ValueError, KeyError, TypeError):
                print(f"aviso: {REGISTRO}:{n} ilegível; ignorada.", file=sys.stderr)
        return itens

    def registrar(self, caminho, demanda, tarefa=None):
        rel = self.relativo(caminho)
        if rel is None:
            raise Erro(f"{caminho}: fora do projeto.")
        if os.path.lexists(self.abs(rel)):
            raise Erro(f"{rel}: já existe; só se registra o que ainda vai ser criado.")
        motivo = self.protecao(rel)
        if motivo:
            raise Erro(f"{rel}: protegido ({motivo}).")
        os.makedirs(self.abs(LOCAL), exist_ok=True)
        item = {"caminho": rel, "demanda": demanda, "tarefa": tarefa,
                "data": dt.datetime.fromtimestamp(self.agora).isoformat(timespec="seconds")}
        with open(self.abs(REGISTRO), "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
        self.registro.append(item)
        return rel

    def baixar_do_registro(self, apagados):
        restantes = [i for i in self.registro if i["caminho"] not in apagados]
        if len(restantes) == len(self.registro):
            return
        tmp = self.abs(REGISTRO) + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(i, ensure_ascii=False) + "\n" for i in restantes)
        os.replace(tmp, self.abs(REGISTRO))
        self.registro = restantes

    # ---------- classificação ----------

    def protecao(self, rel):
        """Motivo para nunca apagar este caminho, ou None. Pasta que contém algo protegido também é protegida."""
        real = self.relativo(rel)
        if real is None:
            return "fora do projeto"
        if real == ".":
            return "raiz do projeto"
        rel = real
        for fixo, motivo in self.fixos.items():
            if _sob(_chave(rel), _chave(fixo)) or _sob(_chave(fixo), _chave(rel)):
                return motivo
        topo = _chave(rel.split("/")[0])
        if topo in CONFIG_HOST and not (_sob(rel, LOCAL) and rel != LOCAL):
            return "configuração do host ou do Git"
        if _chave(rel) in self.versionados:
            return "versionado"
        partes = rel.split("/")
        if not _sob(rel, TMP):
            if any(os.path.lexists(self.abs("/".join(partes[:n] + [".git"]))) for n in range(1, len(partes) + 1)):
                return "dentro de outro repositório"
            if re.fullmatch(r"\.env(\..+)?", partes[-1], re.I):
                return "segredo"
        if any(p.match(rel) for p in self.manter):
            return "limpeza.manter do perfil"
        return None

    def protecao_da_arvore(self, rel):
        """Como protecao(), mas olha também cada arquivo dentro da pasta."""
        motivo = self.protecao(rel)
        if motivo or not _eh_pasta(self.abs(rel)):
            return motivo
        for _, arq in medir(self.abs(rel))[2]:
            dentro = os.path.relpath(arq, self.raiz).replace(os.sep, "/")
            motivo = self.protecao(dentro)
            if motivo:
                return f"contém {dentro}: {motivo}"
        return None

    def _item(self, rel, classe, motivo, medida=None):
        total, novo, _ = medida or medir(self.abs(rel))
        return {"caminho": rel, "bytes": total, "dias": max(0, int((self.agora - novo) // DIA)), "classe": classe, "motivo": motivo}

    def _do_fluxo(self):
        """(rel, demanda, tarefa, motivo) de tudo que o fluxo criou e ainda existe."""
        for demanda in self._pasta(TMP):
            base = f"{TMP}/{demanda}"
            if not _eh_pasta(self.abs(base)):
                yield base, None, None, "pasta de temporários"
                continue
            for tarefa in self._pasta(base):
                yield f"{base}/{tarefa}", demanda, tarefa, "pasta de temporários"
        for i in self.registro:
            if os.path.lexists(self.abs(i["caminho"])):
                yield i["caminho"], i["demanda"], i.get("tarefa"), "registrado pelo fluxo"

    def _pasta(self, rel):
        return sorted(os.listdir(self.abs(rel))) if _eh_pasta(self.abs(rel)) and self.relativo(rel) == rel else []

    def itens(self, demanda=None, tarefa=None):
        saida, vistos = [], set()

        def incluir(rel, classe, motivo, medida=None):
            if rel not in vistos:
                vistos.add(rel)
                saida.append(self._item(rel, classe, motivo, medida))

        for rel, dem, tar, motivo in self._do_fluxo():
            desta = demanda is not None and dem == demanda and (tarefa is None or tar == tarefa)
            if self.protecao(rel) or (tarefa and not desta):
                continue
            medida = medir(self.abs(rel))
            if desta or self.agora - medida[1] >= self.dias * DIA:
                incluir(rel, "descartavel", motivo, medida)
            else:
                incluir(rel, "duvida", f"{motivo}, de outra demanda, com menos de {self.dias} dias", medida)
        if tarefa:
            return saida

        log = self.relativo(perfil_mod.obter(self.perfil, "servico.log", LOCAL + "/servico.log"))
        if log and os.path.isfile(self.abs(log)) and not self.protecao(log):
            medida = medir(self.abs(log))
            if self.agora - medida[1] >= self.dias * DIA:
                incluir(log, "descartavel", "log de execução anterior", medida)
            else:
                incluir(log, "duvida", f"log do serviço com menos de {self.dias} dias", medida)

        if self.tem_git and self.descartaveis:
            for rel in filter(None, (_git(self.raiz, "ls-files", "-o", "-z") or "").split("\0")):
                if not rel.endswith("/") and any(p.match(rel) for p in self.descartaveis) and not self.protecao(rel):
                    if os.path.lexists(self.abs(rel)):
                        incluir(rel, "descartavel", "limpeza.descartaveis do perfil")

        desconhecidos = [f"{LOCAL}/{n}" for n in self._pasta(LOCAL)]
        if self.tem_git:
            nao_versionados = _git(self.raiz, "ls-files", "-o", "--exclude-standard", "--directory", "-z") or ""
            desconhecidos += [r.rstrip("/") for r in nao_versionados.split("\0") if r]
        while desconhecidos:
            rel = desconhecidos.pop(0)
            if _sob(rel, TMP) or rel in vistos or not os.path.lexists(self.abs(rel)) or self.protecao(rel):
                continue
            if any(_sob(v, rel) for v in vistos):  # parte da pasta já foi classificada: olhar item a item
                desconhecidos += [f"{rel}/{n}" for n in self._pasta(rel)]
            else:
                incluir(rel, "duvida", "origem desconhecida")
        return saida

    def recusar_aprovado(self, caminho):
        """(rel, None) se o caminho aprovado pode sair; (texto, motivo) se não."""
        rel = self.relativo(caminho)
        if rel is None:
            return caminho, "fora do projeto"
        if not os.path.lexists(self.abs(rel)):
            return rel, "não existe"
        if not self.tem_git and not (_sob(rel, LOCAL) or any(_sob(rel, i["caminho"]) for i in self.registro)):
            return rel, "projeto sem Git: não dá para saber o que é versionado"
        return rel, self.protecao_da_arvore(rel)

    def remover(self, rel):
        def manter(arq):
            return self.protecao(os.path.relpath(arq, self.raiz).replace(os.sep, "/"))
        liberado, problemas = apagar(self.abs(rel), manter)
        if not os.path.lexists(self.abs(rel)):
            self.baixar_do_registro({rel})
        return liberado, problemas


# ---------- pastas de sessão de IA e worktrees de agentes ----------

def sessoes_ia(bases=None):
    """Pastas de sessão de formatos conhecidos. Hoje: Claude Code em Linux e macOS, <temporário>/claude-<uid>/.

    O formato é interno da ferramenta: o que não for reconhecido fica de fora, sem adivinhar.
    """
    if not hasattr(os, "getuid"):
        return []
    uid = os.getuid()

    def minha_pasta(p):
        try:
            info = os.lstat(p)
        except OSError:
            return False
        return stat.S_ISDIR(info.st_mode) and info.st_uid == uid

    def filhas(p):
        try:
            return [os.path.join(p, n) for n in sorted(os.listdir(p))]
        except OSError:
            return []

    achadas = set()
    for base in bases or (tempfile.gettempdir(), "/tmp"):
        raiz = os.path.join(os.path.realpath(base), f"claude-{uid}")
        for grupo in filhas(raiz) if minha_pasta(raiz) else []:
            nome = os.path.basename(grupo)
            formato = re.compile(r"\d{6,}") if nome == "s" else UUID if nome.startswith("-") else None
            if formato and minha_pasta(grupo):
                achadas.update(p for p in filhas(grupo) if formato.fullmatch(os.path.basename(p)) and minha_pasta(p))
    return sorted(achadas)


def caminhos_em_uso():
    """Diretórios atuais, executáveis e arquivos abertos dos processos visíveis (só Linux; vazio nos outros)."""
    usados = set()
    for pid in filter(str.isdigit, os.listdir("/proc") if os.path.isdir("/proc") else []):
        links = [f"/proc/{pid}/cwd", f"/proc/{pid}/exe"]
        try:
            links += [f"/proc/{pid}/fd/{n}" for n in os.listdir(f"/proc/{pid}/fd")]
        except OSError:
            pass
        for link in links:
            try:
                usados.add(os.readlink(link))
            except OSError:
                pass
    return usados


def _destaques(caminho, arquivos):
    detalhes = [f"maior: {os.path.relpath(a, caminho)} ({tamanho(n)})" for n, a in sorted(arquivos, reverse=True)[:3]]
    suspeitos = sorted({os.path.relpath(a, caminho) for _, a in arquivos
                        if any(fnmatch.fnmatch(os.path.basename(a).lower(), p) for p in DESTAQUE)},
                       key=lambda a: (a.count(os.sep), a))
    if suspeitos:
        resto = f" e mais {len(suspeitos) - 5}" if len(suspeitos) > 5 else ""
        detalhes.append("confira antes, parece cópia de trabalho ou segredo: " + ", ".join(suspeitos[:5]) + resto)
    return detalhes


def itens_ia(sessao_atual=None, bases=None, agora=None, em_uso=None):
    agora = agora or time.time()
    em_uso = caminhos_em_uso() if em_uso is None else em_uso
    atual = os.path.realpath(sessao_atual) if sessao_atual else None
    id_atual = os.environ.get("CLAUDE_CODE_SESSION_ID")
    saida = []
    for pasta in sessoes_ia(bases):
        total, novo, arquivos = medir(pasta)
        if (atual and (_dentro(atual, pasta) or _dentro(pasta, atual))) or os.path.basename(pasta) == id_atual:
            classe, motivo = "protegido", "sessão atual"
        elif any(_dentro(u, pasta) for u in em_uso):
            classe, motivo = "protegido", "em uso por um processo"
        elif agora - novo < DIA:
            classe, motivo = "protegido", "alterada há menos de 24 horas"
        else:
            classe, motivo = "duvida", "sessão de IA" + ("" if arquivos else ", vazia")
        saida.append({"caminho": pasta, "bytes": total, "dias": max(0, int((agora - novo) // DIA)), "classe": classe,
                      "motivo": motivo, "detalhes": _destaques(pasta, arquivos) if classe == "duvida" else []})
    return saida


def itens_worktree(raiz, em_uso=None):
    """Worktrees em .claude/worktrees/: dúvida se nada se perde ao remover; protegido, com o motivo, se não."""
    raiz = os.path.realpath(raiz)
    base = os.path.join(raiz, ".claude", "worktrees")
    em_uso = caminhos_em_uso() if em_uso is None else em_uso
    saida = []
    for bloco in (_git(raiz, "worktree", "list", "--porcelain") or "").split("\n\n"):
        campos = dict((l.split(" ", 1) + [""])[:2] for l in bloco.splitlines() if l)
        caminho = os.path.realpath(campos.get("worktree") or raiz)
        if not _dentro(caminho, base) or caminho == base or not os.path.isdir(caminho):
            continue
        total, novo, _ = medir(caminho)
        mudancas = _git(caminho, "status", "--porcelain", "--ignored", "-z")
        linhas = [l for l in (mudancas or "").split("\0") if l]
        ignorados = [l[3:] for l in linhas if l.startswith("!! ")]
        propria = campos.get("branch")
        outras = [r for r in (_git(raiz, "for-each-ref", "--contains", campos.get("HEAD", ""), "--format=%(refname)",
                                   "refs/heads", "refs/remotes") or "").split() if r != propria]
        motivo = None
        if "locked" in campos:
            motivo = "travado no Git"
        elif mudancas is None:
            motivo = "não foi possível ler o estado"
        elif len(linhas) > len(ignorados):
            motivo = "tem alteração pendente"
        elif not outras:
            motivo = "tem commit que só existe nele"
        elif any(_dentro(u, caminho) for u in em_uso):
            motivo = "em uso por um processo"
        detalhes = ["ignorados que saem junto: " + ", ".join(ignorados[:5])] if ignorados and not motivo else []
        saida.append({"caminho": caminho, "bytes": total, "dias": max(0, int((time.time() - novo) // DIA)),
                      "classe": "protegido" if motivo else "duvida", "motivo": motivo or "worktree de agente (a branch fica)",
                      "detalhes": detalhes, "worktree": True})
    return saida


# ---------- diff: restos de depuração e sobras ----------

def linhas_novas(diff):
    """(arquivo, número, texto) de cada linha adicionada num diff com -U0."""
    arquivo, numero, faltam_menos, faltam_mais = None, 0, 0, 0
    for linha in diff.split("\n"):
        if faltam_menos > 0 and linha.startswith("-"):
            faltam_menos -= 1
        elif faltam_mais > 0 and linha.startswith("+"):
            yield arquivo, numero, linha[1:].rstrip("\r")
            numero, faltam_mais = numero + 1, faltam_mais - 1
        elif linha.startswith("+++ "):
            arquivo = linha[4:].rstrip("\t").removeprefix("b/")
        else:
            m = re.match(r"@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", linha)
            if m:
                faltam_menos, numero, faltam_mais = int(m.group(1) or 1), int(m.group(2)), int(m.group(3) or 1)


def restos(raiz, base=None):
    """Lista de textos 'arquivo:linha motivo'. Sem base: o que ainda não foi commitado; com base: a branch."""
    if base and (base.startswith("-") or _git(raiz, "rev-parse", "--verify", "--quiet", base + "^{commit}") is None):
        raise Erro(f"base '{base}' não encontrada.")
    alvo = f"{base}...HEAD" if base else "HEAD"
    opcoes = ("--no-ext-diff", "--no-color", "--relative")
    diff = _git(raiz, "diff", "-U0", *opcoes, "--src-prefix=a/", "--dst-prefix=b/", alvo)
    if diff is None:
        raise Erro("não foi possível ler o diff (repositório sem commit ou sem Git).")
    linhas = list(linhas_novas(diff))
    novos = [n for n in _git(raiz, "diff", "--name-only", "--diff-filter=A", "-z", *opcoes, alvo).split("\0") if n]
    if not base:
        soltos = [n for n in _git(raiz, "ls-files", "-o", "--exclude-standard", "-z").split("\0") if n and not n.endswith("/")]
        novos += soltos
        for nome in soltos:
            if nome.endswith(tuple(e for exts, _, _ in RESTOS for e in exts)):
                try:
                    with open(os.path.join(raiz, nome), encoding="utf-8", errors="replace") as f:
                        linhas += [(nome, n, t.rstrip("\n")) for n, t in enumerate(f, 1)]
                except OSError:
                    pass
    achados = [f"{arq}:{n} {motivo}" for arq, n, texto in linhas for exts, rx, motivo in RESTOS
               if arq.endswith(exts) and re.search(rx, texto)]
    for nome in novos:
        partes = nome.split("/")
        if any(fnmatch.fnmatch(partes[-1], s) for s in SOBRAS) or PASTAS_SOBRA & set(partes[:-1]):
            achados.append(f"{nome} sobra de teste ou de build")
        elif re.search(r"mock|fixture|fake|stub", partes[-1], re.I):
            radical = partes[-1].split(".")[0]
            usos = (_git(raiz, "grep", "--untracked", "-l", "-z", "-F", "-e", radical) or "").split("\0")
            if not [u for u in usos if u and u != nome]:
                achados.append(f"{nome} mock que nenhum outro arquivo cita")
    return achados


# ---------- saída ----------

def imprimir(itens):
    rotulos = (("descartavel", "Descartáveis (aplicar apaga)"), ("duvida", "Em dúvida (só com aprovação)"),
               ("protegido", "Mantidos"))
    for classe, rotulo in rotulos:
        grupo = sorted((i for i in itens if i["classe"] == classe), key=lambda i: -i["bytes"])
        if not grupo:
            continue
        print(f"{rotulo}: {len(grupo)}, {tamanho(sum(i['bytes'] for i in grupo))}")
        mostrar = grupo[:5] if classe == "protegido" else grupo  # mantido não pede decisão: bastam os maiores
        for i in mostrar:
            print(f"  {i['caminho']}  {tamanho(i['bytes'])}, {i['dias']} dia(s), {i['motivo']}")
            for detalhe in i.get("detalhes", []):
                print(f"      {detalhe}")
        if len(mostrar) < len(grupo):
            print(f"  e mais {len(grupo) - len(mostrar)}")
    if not itens:
        print("nada a limpar")


def aplicar(projeto, demanda=None, tarefa=None, aprovados=(), externos=()):
    """externos: itens de itens_ia()/itens_worktree(). → (bytes liberados, [apagados], [problemas])."""
    liberado, apagados, problemas = 0, [], []
    externos = {os.path.normcase(i["caminho"]): i for i in externos}
    alvos = [i["caminho"] for i in projeto.itens(demanda, tarefa) if i["classe"] == "descartavel"]
    for caminho in aprovados:
        externo = externos.get(os.path.normcase(_real(os.path.join(projeto.raiz, caminho))))
        if externo:
            if externo["classe"] != "duvida":
                problemas.append(f"{externo['caminho']}: recusado ({externo['motivo']})")
                continue
            if externo.get("worktree"):
                saiu = _git(projeto.raiz, "worktree", "remove", externo["caminho"]) is not None
                n, falhas = (externo["bytes"], []) if saiu else (0, [f"{externo['caminho']}: o Git recusou a remoção"])
            else:
                n, falhas = apagar(externo["caminho"])
            liberado += n
            problemas += falhas
            if not os.path.lexists(externo["caminho"]):
                apagados.append(externo["caminho"])
            continue
        rel, motivo = projeto.recusar_aprovado(caminho)
        if motivo:
            problemas.append(f"{rel}: recusado ({motivo})")
        elif rel not in alvos:
            alvos.append(rel)
    for rel in alvos:
        if not os.path.lexists(projeto.abs(rel)):
            continue  # já saiu junto com uma pasta
        n, falhas = projeto.remover(rel)
        liberado += n
        problemas += falhas
        if not os.path.lexists(projeto.abs(rel)):
            apagados.append(rel)
    # Registro de arquivo que já não existe não pode valer para outro que alguém crie depois com o mesmo nome.
    projeto.baixar_do_registro({i["caminho"] for i in projeto.registro
                                if demanda and i["demanda"] == demanda and tarefa in (None, i.get("tarefa"))
                                and not os.path.lexists(projeto.abs(i["caminho"]))})
    return liberado, apagados, problemas


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="acao", required=True)
    for nome in ("listar", "aplicar", "registrar"):
        p = sub.add_parser(nome)
        p.add_argument("--demanda", required=nome == "registrar")
        p.add_argument("--tarefa")
        if nome == "registrar":
            p.add_argument("caminho")
        else:
            p.add_argument("--ia", action="store_true")
            p.add_argument("--sessao-atual", metavar="DIR")
    sub.choices["listar"].add_argument("--json", action="store_true")
    sub.choices["aplicar"].add_argument("--aprovar", action="append", default=[], metavar="CAMINHO")
    sub.add_parser("restos").add_argument("--base")
    a = ap.parse_args(argv)
    if a.acao != "restos" and a.tarefa and not a.demanda:
        ap.error("--tarefa exige --demanda")
    try:
        raiz, perfil = perfil_mod.carregar()
        if not raiz:
            raise Erro("sem .claude/projeto.json a partir deste diretório.")
        invalidos = [m for n, m in perfil_mod.validar(perfil) if n == "erro"]
        if invalidos:
            raise Erro("perfil inválido: " + " ".join(invalidos))
        if a.acao == "restos":
            achados = restos(raiz, a.base)
            print("\n".join(achados) or "nenhum resto encontrado")
            return 1 if achados else 0
        projeto = Projeto(raiz, perfil)
        if a.acao == "registrar":
            print("registrado:", projeto.registrar(a.caminho, a.demanda, a.tarefa))
            return 0
        externos = itens_ia(a.sessao_atual) + itens_worktree(projeto.raiz) if a.ia else []
        if a.acao == "listar":
            itens = projeto.itens(a.demanda, a.tarefa) + externos
            if a.json:
                print(json.dumps(itens, ensure_ascii=False, indent=2))
            else:
                imprimir(itens)
            return 0
        liberado, apagados, problemas = aplicar(projeto, a.demanda, a.tarefa, a.aprovar, externos)
    except (Erro, ValueError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 2
    for c in apagados:
        print("apagado:", c)
    print(f"{len(apagados)} item(ns), {tamanho(liberado)} liberados")
    for p in problemas:
        print("não apagado:", p, file=sys.stderr)
    return 1 if problemas else 0


if __name__ == "__main__":
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
