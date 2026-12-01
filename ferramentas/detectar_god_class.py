"""Detector de God Class (F5).

Percorre os arquivos .py de uma pasta, mede cada classe pela AST do Python e
aponta como God Class toda classe que passa de pelo menos um limite:

- número de métodos        (classe que faz coisas demais)
- número de linhas         (classe grande demais)
- atributos de instância   (classe que guarda estado demais)

Uso: python ferramentas/detectar_god_class.py src --saida smells.json
"""
import argparse
import ast
import json
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

MAX_METODOS = 10
MAX_LINHAS = 100
MAX_ATRIBUTOS = 7


@dataclass(frozen=True)
class MetricasClasse:
    classe: str
    arquivo: str
    linha: int
    metodos: int
    linhas: int
    atributos: int


@dataclass(frozen=True)
class GodClass:
    metricas: MetricasClasse
    motivos: tuple[str, ...]

    @property
    def titulo(self) -> str:
        return f"God Class: {self.metricas.classe} ({self.metricas.arquivo})"


def medir_codigo(codigo: str, arquivo: str) -> list[MetricasClasse]:
    arvore = ast.parse(codigo, filename=arquivo)
    classes = [no for no in ast.walk(arvore) if isinstance(no, ast.ClassDef)]
    return [_medir_classe(classe, arquivo) for classe in classes]


def medir_pasta(pasta: Path) -> list[MetricasClasse]:
    metricas: list[MetricasClasse] = []
    for caminho in sorted(pasta.rglob("*.py")):
        codigo = caminho.read_text(encoding="utf-8")
        metricas.extend(medir_codigo(codigo, caminho.as_posix()))
    return metricas


def motivos(metricas: MetricasClasse) -> tuple[str, ...]:
    limites = [
        ("métodos", metricas.metodos, MAX_METODOS),
        ("linhas", metricas.linhas, MAX_LINHAS),
        ("atributos de instância", metricas.atributos, MAX_ATRIBUTOS),
    ]
    return tuple(
        f"{valor} {nome} (limite: {limite})"
        for nome, valor, limite in limites
        if valor > limite
    )


def encontrar_god_classes(metricas: list[MetricasClasse]) -> list[GodClass]:
    candidatas = [GodClass(m, motivos(m)) for m in metricas]
    return [candidata for candidata in candidatas if candidata.motivos]


def _medir_classe(classe: ast.ClassDef, arquivo: str) -> MetricasClasse:
    metodos = [
        no
        for no in classe.body
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    return MetricasClasse(
        classe=classe.name,
        arquivo=arquivo,
        linha=classe.lineno,
        metodos=len(metodos),
        linhas=classe.end_lineno - classe.lineno + 1,
        atributos=len(_atributos_de_instancia(metodos)),
    )


def _atributos_de_instancia(metodos: list[ast.FunctionDef]) -> set[str]:
    nomes: set[str] = set()
    for metodo in metodos:
        for no in ast.walk(metodo):
            if _e_atribuicao_em_self(no):
                nomes.add(no.attr)
    return nomes


def _e_atribuicao_em_self(no: ast.AST) -> bool:
    return (
        isinstance(no, ast.Attribute)
        and isinstance(no.ctx, ast.Store)
        and isinstance(no.value, ast.Name)
        and no.value.id == "self"
    )


def _como_dict(god_class: GodClass) -> dict:
    return {
        **asdict(god_class.metricas),
        "motivos": list(god_class.motivos),
        "titulo": god_class.titulo,
    }


def _relatorio(god_classes: list[GodClass]) -> str:
    if not god_classes:
        return "Nenhuma God Class encontrada."
    linhas = [f"{len(god_classes)} God Class(es) encontrada(s):"]
    for god_class in god_classes:
        local = f"{god_class.metricas.arquivo}:{god_class.metricas.linha}"
        linhas.append(f"- {god_class.metricas.classe} ({local}): ")
        linhas[-1] += "; ".join(god_class.motivos)
    return "\n".join(linhas)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pasta", type=Path)
    parser.add_argument("--saida", type=Path, help="arquivo JSON com os smells")
    args = parser.parse_args(argv)

    god_classes = encontrar_god_classes(medir_pasta(args.pasta))
    relatorio = _relatorio(god_classes)
    print(relatorio)
    _escrever_resumo_do_github(relatorio)
    if args.saida:
        dados = [_como_dict(god_class) for god_class in god_classes]
        conteudo = json.dumps(dados, ensure_ascii=False, indent=2)
        args.saida.write_text(conteudo, encoding="utf-8")
    return 0


def _escrever_resumo_do_github(relatorio: str) -> None:
    resumo = os.environ.get("GITHUB_STEP_SUMMARY")
    if resumo:
        with open(resumo, "a", encoding="utf-8") as arquivo:
            arquivo.write(f"## Detecção de God Class\n\n{relatorio}\n")


if __name__ == "__main__":
    sys.exit(main())
