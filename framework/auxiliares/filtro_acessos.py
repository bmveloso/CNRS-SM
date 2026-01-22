"""Este módulo define a classe FiltroAcessos que aplica critérios de filtragem aos acessos."""

from typing import Optional, Tuple
from auxiliares.acesso import Acesso
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_uteis import div_safe, format_num_pts as fnp, fftp


class FiltroAcessos:
    """Classe que define um filtro de acessos."""

    def __init__(
        self,
        n_acessos: Tuple[int, int] = (2, 200),
        n_sessoes: Tuple[int, int] = (1, 100),
        t_leitura: Tuple[int, int] = (3, 1800),
    ):
        """
        Inicializa o filtro com os critérios de filtragem.
        Útil para evitar acessos de usuários potencialmente não humanos.

        Args:
            n_acessos Tuple[int, int]: Número minimo e máximo de acessos permitidos por usuário.
                Default: (2, 200).
            n_sessoes Tuple[int, int]: Número minimo e máximo de sessões permitidas por usuário.
                Default: (1, 100).
            tempo_leitura Tuple[int, int]: Tempo mínimo e maimo de leitura em segundos.
                Default: (3, 1800). 1800s == 30minutos
            ATENÇÃO PARA DESATIVAR O FILTRO UTILIZE VALORES ABRANGENTES:
                (0, 999_999), (0, 999_999), (0, 999_999) respectivamente
            .
        """
        (self.min_acessos, self.max_acessos) = n_acessos
        (self.min_sessoes, self.max_sessoes) = n_sessoes
        (self.min_t_leitura, self.max_t_leitura) = t_leitura
        self.permitidos = 0
        self.total = 0
        self.filtrados = [0] * 6

    def acesso_valido(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> bool:
        """
        Aplica os critérios de filtragem ao acesso.

        Args:
            acesso (Acesso): O objeto de acesso a ser filtrado.
            ctxto_u (ContextoUsuario): O contexto do usuário associado ao acesso.

        Returns:
            bool: True se o acesso passar nos filtros, False caso contrário.
        """
        filtros = [
            (ctxto_u.qtd_acessos < self.min_acessos, 0),
            (ctxto_u.qtd_acessos > self.max_acessos, 1),
            (ctxto_u.qtd_sessoes < self.min_sessoes, 2),
            (ctxto_u.qtd_sessoes > self.max_sessoes, 3),
        ]

        if ctxto_u.prox_ts:
            duracao = ctxto_u.prox_ts - acesso.ts_corrente
            filtros.extend(
                [
                    (duracao < self.min_t_leitura, 4),
                    (duracao > self.max_t_leitura, 5),
                ]
            )

        filtrado = any(cond for cond, _ in filtros)
        for cond, idx in filtros:
            if cond:
                self.filtrados[idx] += 1

        self.total += 1
        if filtrado:
            return False

        self.permitidos += 1
        return True

    def __str__(self) -> str:
        """Retorna uma representação em string do objeto."""
        return (
            f"Filtro dos Acessos ("
            f"n. acessos [{self.min_acessos}, {self.max_acessos}] | "
            f"n. sessões [{self.min_sessoes}, {self.max_sessoes}] | "
            f"t. leitura [{self.min_t_leitura}, {self.max_t_leitura}] segundos):"
        )

    def print_resultados(self) -> None:
        """Imprime os valores de acessos permitidos e filtrados."""
        if self.total == 0:
            print("\n\tNenhum acesso processado ainda.")
            return

        n_filt = self.total - self.permitidos
        s_filt = self.filtrados
        perm_perc = fftp(div_safe(self.permitidos * 100, self.total))
        filt_perc = fftp(div_safe(n_filt * 100, self.total))

        print(f"\n\t{str(self)}")
        print(f"\t\tPermitidos: {fnp(self.permitidos)} ({perm_perc}%)")
        print(f"\t\tFiltrados: {fnp(n_filt)} ({filt_perc}%)")
        print(f"\t\tTotal: {fnp(self.total)}\n")

        if n_filt == 0:
            return

        categorias = [
            "< n. min. acessos",
            "> n. max. acessos",
            "< n. min. sessões",
            "> n. max. sessões",
            "< t. min. leitura",
            "> t. max. leitura",
        ]

        print("\t\tDetalhes dos filtros:")
        for i, categoria in enumerate(categorias):
            perc = fftp(div_safe(s_filt[i] * 100, n_filt))
            print(f"\t\t\t{categoria}: {fnp(s_filt[i])} ({perc}%)")

    def resetar_contadores(self) -> None:
        """Reseta os contadores de acessos permitidos e filtrados."""
        self.permitidos = self.total = 0
        self.filtrados = [0] * 6
