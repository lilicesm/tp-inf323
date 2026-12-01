"""Administração da república (F3, F4, F14, F21, F23)."""
from datetime import datetime, timedelta
from decimal import Decimal

LIMITE_AVISO = 500
VALIDADE_CONVITE = timedelta(hours=48)


class GerenciadorRepublica:
    """Cuida de moradores, convites, despesas, avisos e configurações."""

    def __init__(self, nome: str, dia_fechamento: int) -> None:
        self.nome = nome
        self.dia_fechamento = dia_fechamento
        self.moradores: dict[str, str] = {}
        self.inativos: set[str] = set()
        self.convites: dict[str, datetime] = {}
        self.despesas: list[tuple[str, Decimal]] = []
        self.avisos: list[str] = []
        self.administrador: str | None = None

    def adicionar_morador(self, morador_id: str, nome: str) -> None:
        self.moradores[morador_id] = nome
        if self.administrador is None:
            self.administrador = morador_id

    def desativar_morador(self, morador_id: str) -> None:
        self.inativos.add(morador_id)

    def moradores_ativos(self) -> list[str]:
        return [m for m in self.moradores if m not in self.inativos]

    def transferir_administracao(self, morador_id: str) -> None:
        self.administrador = morador_id

    def gerar_convite(self, codigo: str, agora: datetime) -> None:
        self.convites[codigo] = agora + VALIDADE_CONVITE

    def usar_convite(self, codigo: str, agora: datetime) -> bool:
        validade = self.convites.pop(codigo, None)
        return validade is not None and agora <= validade

    def registrar_despesa(self, descricao: str, valor: Decimal) -> None:
        self.despesas.append((descricao, valor.quantize(Decimal("0.01"))))

    def total_despesas(self) -> Decimal:
        return sum((valor for _, valor in self.despesas), Decimal("0"))

    def valor_por_morador(self) -> Decimal:
        ativos = len(self.moradores_ativos()) or 1
        return (self.total_despesas() / ativos).quantize(Decimal("0.01"))

    def publicar_aviso(self, texto: str) -> None:
        self.avisos.append(texto[:LIMITE_AVISO])

    def remover_aviso(self, indice: int) -> None:
        del self.avisos[indice]

    def alterar_dia_fechamento(self, dia: int) -> None:
        self.dia_fechamento = dia


class PainelAdministrativo:
    """Reúne indicadores, notificações e relatórios da república."""

    def __init__(self) -> None:
        self.concluidas: dict[str, int] = {}
        self.atrasadas: dict[str, int] = {}
        self.notificacoes: list[str] = []
        self.silencio_inicio = 22
        self.silencio_fim = 7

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
        if self.em_horario_silencioso(hora):
            return False
        self.notificacoes.append(mensagem)
        return True

    def em_horario_silencioso(self, hora: int) -> bool:
        return hora >= self.silencio_inicio or hora < self.silencio_fim

    def configurar_silencio(self, inicio: int, fim: int) -> None:
        self.silencio_inicio = inicio
        self.silencio_fim = fim

    def limpar_notificacoes(self) -> None:
        self.notificacoes.clear()

    def resumo(self) -> dict[str, int]:
        return {
            "concluidas": sum(self.concluidas.values()),
            "atrasadas": sum(self.atrasadas.values()),
            "notificacoes": len(self.notificacoes),
        }
