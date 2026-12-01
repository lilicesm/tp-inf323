"""Abre uma issue no GitHub para cada God Class detectada (F5).

Regras:
- Se já existe issue ABERTA com o mesmo título, não abre outra (sem duplicar).
- Issues citadas no commit com palavra de fechamento ("Closes #12", "Fixes #12",
  "Resolves #12") contam como fechadas: o GitHub as fecha ao receber o push.
  Assim, se a refatoração não removeu o smell, uma nova issue é aberta na hora.

Uso (no GitHub Actions):
    python ferramentas/registrar_issues.py smells.json
Variáveis: GH_TOKEN, GITHUB_REPOSITORY, GITHUB_SHA, GITHUB_SERVER_URL,
COMMIT_MESSAGE.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROTULO = "god-class"
FECHAMENTO = re.compile(
    r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+#(\d+)", re.IGNORECASE
)


def issues_fechadas_pelo_commit(mensagem: str) -> set[int]:
    return {int(numero) for numero in FECHAMENTO.findall(mensagem)}


def smells_sem_issue(
    smells: list[dict], abertas: list[dict], fechadas: set[int]
) -> list[dict]:
    titulos_abertos = {
        issue["title"] for issue in abertas if issue["number"] not in fechadas
    }
    return [smell for smell in smells if smell["titulo"] not in titulos_abertos]


def corpo_da_issue(smell: dict, commit_url: str) -> str:
    motivos = "\n".join(f"- {motivo}" for motivo in smell["motivos"])
    return (
        "O pipeline de CI/CD detectou o code smell **God Class** na classe "
        f"`{smell['classe']}` em `{smell['arquivo']}`, linha {smell['linha']}.\n\n"
        f"**Limites ultrapassados:**\n{motivos}\n\n"
        f"**Métricas:** {smell['metodos']} métodos · {smell['linhas']} linhas · "
        f"{smell['atributos']} atributos de instância\n\n"
        f"Commit analisado: {commit_url}\n\n"
        "Sugestão: dividir a classe por responsabilidade (Extract Class). "
        "Para fechar esta issue, cite-a no commit da refatoração, por exemplo "
        "`Closes #<número>`. Se o smell continuar, o pipeline abre uma nova issue."
    )


def _gh(*argumentos: str) -> str:
    resultado = subprocess.run(
        ["gh", *argumentos], check=True, capture_output=True, text=True
    )
    return resultado.stdout


def _issues_abertas() -> list[dict]:
    saida = _gh(
        "issue", "list", "--label", ROTULO, "--state", "open",
        "--limit", "200", "--json", "number,title",
    )
    return json.loads(saida)


def _abrir_issue(smell: dict, commit_url: str) -> None:
    url = _gh(
        "issue", "create", "--label", ROTULO, "--title", smell["titulo"],
        "--body", corpo_da_issue(smell, commit_url),
    )
    print(f"Issue aberta: {url.strip()}")


def main(argv: list[str]) -> int:
    smells = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    fechadas = issues_fechadas_pelo_commit(os.environ.get("COMMIT_MESSAGE", ""))
    _gh("label", "create", ROTULO, "--color", "B60205", "--force",
        "--description", "Code smell detectado pelo pipeline")
    novos = smells_sem_issue(smells, _issues_abertas(), fechadas)
    commit_url = "{}/{}/commit/{}".format(
        os.environ.get("GITHUB_SERVER_URL", "https://github.com"),
        os.environ.get("GITHUB_REPOSITORY", ""),
        os.environ.get("GITHUB_SHA", ""),
    )
    for smell in novos:
        _abrir_issue(smell, commit_url)
    print(f"{len(smells)} smell(s) detectado(s), {len(novos)} issue(s) nova(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
