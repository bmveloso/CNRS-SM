#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos recomendadores não-personalizados baseados em Popularidade"""

from heapq import nlargest
from math import ceil
from typing import Optional
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.constantes import N_REC_JOA
from sistemas_de_recomendacao.sr10_np_popularidade import SRPopularidade


class SRPopularidadeDecaimento(SRPopularidade):
    """Classe do Sistema de Recomendação Não-Personalizado de Popularidade com Fator de Decaimento.
    Esta versão é ajustada uma única vez e mantém a lista de itens mais populares. O factor de
    decaimento é aplicado a cada reajuste."""

    def __init__(
        self,
        nome: str = "Não-Personalizado;Popularidade;Sem Reajustes;Com Decaimento",
        alias: Optional[str] = None,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
        decaimento: float = 0.1,
    ) -> None:
        """Este método inicializa o Sistema de Recomendação Não-Personalizado de Popularidade com
        Decaimento a cada reajuste.

        Args:
            nome (str, optional): nome do sistema.
                Defaults to "Não-Personalizado;Popularidade;Sem Reajustes;Com Decaimento;".
            alias (str): alias do sistema de recomendação para o teste
            n_recs (int, optional): Número de itens para recomendar.
                Defaults to N_REC_JOA.
            n_tops (int, optional): Número de itens para manter na memória.
                Defaults to N_REC_JOA.
            rec_alvo (bool, optional): Permitir recomendar o próprio item alvo.
                Defaults to False.
            decaimento (float, optional): Fator de decaimento para o reajuste da popularidade.
                Defaults to 0.1.
        """
        self.fator_reajuste = 1 - decaimento
        if alias is None:
            alias = (
                f"12-POP_Dec_NR{n_recs}_NT{n_tops}"
                f"{'_A' if n_tops>n_recs else ''}"
                f"{'_RA' if rec_alvo else ''}_FD{decaimento}"
            )
        super().__init__(nome, alias, n_recs, n_tops, rec_alvo)

    def get_parametros_especificos(self):
        return f"decaimento: {round(1 - self.fator_reajuste, 2)}"

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        s_pop = self.acessos
        s_fator_reajuste = self.fator_reajuste
        # Aplica o fator de decaimento a cada reajuste
        for item_id, valor_antigo in s_pop.items():
            s_pop[item_id] = ceil(valor_antigo * s_fator_reajuste)

        # ordenação parcial para pegar somente os num_recs primeiros itens para recomendar
        self.top_itens = nlargest(self.n_tops, s_pop, lambda i: s_pop[i])

        # Atualiza mapa auxiliar para acesso rápido à posição
        self._top_itens_map = {item: idx for idx, item in enumerate(self.top_itens)}
