import json

import pytest

from detectar_god_class import (
    MAX_ATRIBUTOS,
    MAX_LINHAS,
    MAX_METODOS,
    encontrar_god_classes,
    main,
    medir_codigo,
)

def _classe_com_metodos(quantidade: int) -> str:
    metodo = "    def m{0}(self):\n        return {0}\n"
    metodos = "".join(metodo.format(i) for i in range(quantidade))
    return f"class Grande:\n{metodos}"


def _classe_com_atributos(quantidade: int) -> str:
    atribuicoes = "".join(f"        self.a{i} = {i}\n" for i in range(quantidade))
    return f"class Estado:\n    def __init__(self):\n{atribuicoes}"


def _classe_com_linhas(quantidade: int) -> str:
    corpo = "".join(f"        x{i} = {i}\n" for i in range(quantidade - 3))
    return f"class Longa:\n    def f(self):\n{corpo}        return 0\n"


@pytest.mark.requisito("F5")
def test_mede_metodos_linhas_e_atributos():
    codigo = (
        "class C:\n"
        "    def __init__(self):\n"
        "        self.a = 1\n"
        "        self.b = 2\n"
        "    def f(self):\n"
        "        self.a = 3\n"
    )
    [metricas] = medir_codigo(codigo, "c.py")
    assert (metricas.metodos, metricas.linhas, metricas.atributos) == (2, 6, 2)


@pytest.mark.requisito("F5")
@pytest.mark.parametrize(
    "codigo",
    [
        _classe_com_metodos(MAX_METODOS),
        _classe_com_atributos(MAX_ATRIBUTOS),
        _classe_com_linhas(MAX_LINHAS),
    ],
)
def test_classe_no_limite_nao_e_god_class(codigo):
    assert encontrar_god_classes(medir_codigo(codigo, "x.py")) == []


@pytest.mark.requisito("F5")
@pytest.mark.parametrize(
    ("codigo", "motivo"),
    [
        (_classe_com_metodos(MAX_METODOS + 1), "métodos"),
        (_classe_com_atributos(MAX_ATRIBUTOS + 1), "atributos de instância"),
        (_classe_com_linhas(MAX_LINHAS + 1), "linhas"),
    ],
)
def test_classe_acima_de_um_limite_e_god_class(codigo, motivo):
    [god_class] = encontrar_god_classes(medir_codigo(codigo, "x.py"))
    assert motivo in god_class.motivos[0]


@pytest.mark.requisito("F5")
def test_titulo_identifica_classe_e_arquivo():
    codigo = _classe_com_metodos(MAX_METODOS + 1)
    [god_class] = encontrar_god_classes(medir_codigo(codigo, "src/x.py"))
    assert god_class.titulo == "God Class: Grande (src/x.py)"


@pytest.mark.requisito("F5")
def test_pasta_sem_god_class_gera_lista_vazia(tmp_path):
    (tmp_path / "pequena.py").write_text(_classe_com_metodos(2))
    saida = tmp_path / "smells.json"
    main([str(tmp_path), "--saida", str(saida)])
    assert json.loads(saida.read_text(encoding="utf-8")) == []


@pytest.mark.requisito("F5")
def test_main_grava_json_e_resumo_do_github(tmp_path, monkeypatch, capsys):
    (tmp_path / "grande.py").write_text(_classe_com_metodos(MAX_METODOS + 1))
    resumo = tmp_path / "resumo.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(resumo))
    saida = tmp_path / "smells.json"

    main([str(tmp_path), "--saida", str(saida)])

    [smell] = json.loads(saida.read_text(encoding="utf-8"))
    assert smell["classe"] == "Grande"
    assert "1 God Class" in capsys.readouterr().out
    assert "Grande" in resumo.read_text(encoding="utf-8")
