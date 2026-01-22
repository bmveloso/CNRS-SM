#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define as classes dos Sistemas de Recomendação baseado em coocorrencia."""

from math import ceil
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.constantes import N_REC_JOA
from sistemas_de_recomendacao.sr30_fc_coocorrencia import SRCoocorrencia


class SRCoocorrenciaDecaimento(SRCoocorrencia):
    """Sistema de recomendação baseado em coocorrencia de itens sem ajuste temporal"""

    def __init__(
        self,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
        decaimento: float = 0.1,
    ):
        """Esta classe define o sistema de recomendação baseado em coocorrencia de itens com fator
        de decaimento da coocorrencia.

        Args:
            n_recs (int, optional): número de itens para recomendar.
                Defaults to N_REC_JOA.
            n_tops (int, optional): número de itens para manter na memória.
                Defaults to N_REC_JOA.
            rec_alvo (bool, optional): permitir recomendar o próprio item alvo.
                Defaults to False.
            decaimento (float, optional): fator de decaimento da coocorrencia.
                Defaults to 0.1.
        """
        nome = (
            "Filtragem Colaborativa;Modelo;Coocorrência;Ajuste Instantâneo + Decaimento"
        )
        self.fator_reajuste = 1 - decaimento
        alias = (
            f"31-COO+Dec_NR{n_recs}_NT{n_tops}"
            f"{'_A' if n_tops>n_recs else ''}"
            f"{'_RA' if rec_alvo else ''}_FD{decaimento}"
        )
        super().__init__(nome, alias, n_recs, n_tops, rec_alvo)

    def get_parametros_especificos(self) -> str:
        return f"decaimento: {round(1 - self.fator_reajuste, 2)}"

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        # ordenação parcial para pegar somente os num_recs primeiros itens para recomendar
        s_cooc_itens = self.coocorrencia_itens
        s_fator_reaj = self.fator_reajuste

        for dic_cooc in s_cooc_itens.values():
            for item_cooc, valor_antigo in dic_cooc.items():
                dic_cooc[item_cooc] = ceil(valor_antigo * s_fator_reaj)
