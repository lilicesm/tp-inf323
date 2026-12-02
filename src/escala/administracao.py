"""Administração da república (F3, F4, F14, F21, F23)."""
from datetime import datetime, timedelta
from decimal import Decimal

LIMITE_AVISO = 500
VALIDADE_CONVITE = timedelta(hours=48)


class CadastroDeMoradores:
    """Moradores ativos/inativos e quem administra a república (F23)."""

    def __init__(self) -> None:
        self.moradores: dict[str, str] = {}
        self.inativos: set[str] = set()
        self.administrador: str | None = None

    def adicionar(self, morador_id: str, nome: str) -> None:
        self.moradores[morador_id] = nome
        if self.administrador is None:
            self.administrador = morador_id

    def desativar(self, morador_id: str) -> None:
        self.inativos.add(morador_id)

    def ativos(self) -> list[str]:
        return [m for m in self.moradores if m not in self.inativos]

    def transferir_administracao(self, morador_id: str) -> None:
        self.administrador = morador_id


class Convites:
    """Códigos de convite de uso único com validade de 48 h (F4, NF4.1)."""

    def __init__(self) -> None:
        self.validade: dict[str, datetime] = {}

    def gerar(self, codigo: str, agora: datetime) -> None:
        self.validade[codigo] = agora + VALIDADE_CONVITE

    def usar(self, codigo: str, agora: datetime) -> bool:
        validade = self.validade.pop(codigo, None)
        return validade is not None and agora <= validade


class CaixaDeDespesas:
    """Despesas comuns com valores em reais, 2 casas decimais (F14, NF14.1)."""

    def __init__(self) -> None:
        self.despesas: list[tuple[str, Decimal]] = []

    def registrar(self, descricao: str, valor: Decimal) -> None:
        self.despesas.append((descricao, valor.quantize(Decimal("0.01"))))

    def total(self) -> Decimal:
        return sum((valor for _, valor in self.despesas), Decimal("0"))

    def valor_por_morador(self, quantidade_de_moradores: int) -> Decimal:
        divisor = quantidade_de_moradores or 1
        return (self.total() / divisor).quantize(Decimal("0.01"))


class Mural:
    """Avisos da casa com limite de 500 caracteres (F21, NF21.2)."""

    def __init__(self) -> None:
        self.avisos: list[str] = []

    def publicar(self, texto: str) -> None:
        self.avisos.append(texto[:LIMITE_AVISO])

    def remover(self, indice: int) -> None:
        del self.avisos[indice]


class Republica:
    """Junta as partes; cada responsabilidade fica na sua classe."""

    def __init__(self, nome: str, dia_fechamento: int) -> None:
        self.nome = nome
        self.dia_fechamento = dia_fechamento
        self.moradores = CadastroDeMoradores()
        self.convites = Convites()
        self.despesas = CaixaDeDespesas()
        self.mural = Mural()

    def alterar_dia_fechamento(self, dia: int) -> None:
        self.dia_fechamento = dia


class PreferenciasDeNotificacao:
    """Horário silencioso das notificações (NF19.1)."""

    def __init__(self) -> None:
        self.silencio_inicio = 22
        self.silencio_fim = 7

    def em_horario_silencioso(self, hora: int) -> bool:
        return hora >= self.silencio_inicio or hora < self.silencio_fim

    def configurar_silencio(self, inicio: int, fim: int) -> None:
        self.silencio_inicio = inicio
        self.silencio_fim = fim


class PainelAdministrativo:
    """Reúne indicadores, notificações e relatórios da república."""

    def __init__(self) -> None:
        self.concluidas: dict[str, int] = {}
        self.atrasadas: dict[str, int] = {}
        self.notificacoes: list[str] = []
        self.preferencias = PreferenciasDeNotificacao()

    def registrar_conclusao(self, morador_id: str) -> None:
        self.concluidas[morador_id] = self.concluidas.get(morador_id, 0) + 1

    def registrar_atraso(self, morador_id: str) -> None:
        self.atrasadas[morador_id] = self.atrasadas.get(morador_id, 0) + 1

    def total_do_morador(self, morador_id: str) -> int:
        concluidas = self.concluidas.get(morador_id, 0)
        return concluidas + self.atrasadas.get(morador_id, 0)

    def percentual_cumprimento(self, morador_id: str) -> float:
        total = self.total_do_morador(morador_id)
        return self.concluidas.get(morador_id, 0) / total if total else 1.0

    def em_dia(self, morador_id: str) -> bool:
        return self.atrasadas.get(morador_id, 0) == 0

    def ranking(self) -> list[str]:
        return sorted(self.concluidas, key=self.percentual_cumprimento, reverse=True)

    def mais_atrasado(self) -> str | None:
        return max(self.atrasadas, key=self.atrasadas.get, default=None)

    def zerar_indicadores(self) -> None:
        self.concluidas.clear()
        self.atrasadas.clear()

    def notificar(self, mensagem: str, hora: int) -> bool:
        if self.preferencias.em_horario_silencioso(hora):
            return False
        self.notificacoes.append(mensagem)
        return True

    def limpar_notificacoes(self) -> None:
        self.notificacoes.clear()

    def resumo(self) -> dict[str, int]:
        return {
            "concluidas": sum(self.concluidas.values()),
            "atrasadas": sum(self.atrasadas.values()),
            "notificacoes": len(self.notificacoes),
        }
