import pytest

from registrar_issues import (
    corpo_da_issue,
    issues_fechadas_pelo_commit,
    smells_sem_issue,
)

SMELL = {
    "classe": "Painel",
    "arquivo": "src/escala/painel.py",
    "linha": 3,
    "metodos": 12,
    "linhas": 80,
    "atributos": 2,
    "motivos": ["12 métodos (limite: 10)"],
    "titulo": "God Class: Painel (src/escala/painel.py)",
}


@pytest.mark.requisito("F5")
@pytest.mark.parametrize(
    ("mensagem", "numeros"),
    [
        ("Remove smell. Closes #42", {42}),
        ("refactor: divide classe\n\nFixes #3 e resolves #7", {3, 7}),
        ("closed #5, Resolved: #6", {5, 6}),
        ("feat: cita a issue #9 sem fechar", set()),
    ],
)
def test_le_issues_fechadas_na_mensagem_do_commit(mensagem, numeros):
    assert issues_fechadas_pelo_commit(mensagem) == numeros


@pytest.mark.requisito("F5")
def test_abre_issue_para_smell_novo():
    assert smells_sem_issue([SMELL], abertas=[], fechadas=set()) == [SMELL]


@pytest.mark.requisito("F5")
def test_nao_duplica_issue_aberta_para_o_mesmo_smell():
    abertas = [{"number": 4, "title": SMELL["titulo"]}]
    assert smells_sem_issue([SMELL], abertas, fechadas=set()) == []


@pytest.mark.requisito("F5")
def test_reabre_quando_o_commit_fecha_a_issue_mas_o_smell_continua():
    abertas = [{"number": 4, "title": SMELL["titulo"]}]
    assert smells_sem_issue([SMELL], abertas, fechadas={4}) == [SMELL]


@pytest.mark.requisito("F5")
def test_corpo_da_issue_traz_metricas_motivo_e_commit():
    corpo = corpo_da_issue(SMELL, "https://github.com/x/y/commit/abc")
    assert "12 métodos (limite: 10)" in corpo
    assert "src/escala/painel.py" in corpo
    assert "commit/abc" in corpo
