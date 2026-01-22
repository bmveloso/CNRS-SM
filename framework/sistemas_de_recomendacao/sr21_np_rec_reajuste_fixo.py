#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos recomendadores não-personalizados baseados em Recência"""

from typing import List
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA, SEGUNDOS_UM_DIA, recencia_to_str
from sistemas_de_recomendacao.sr20_np_recencia import SRRecencia


class SRRecenciaReajusteFixo(SRRecencia):
    """Sistema de Recomendação não personalizado de Recência dos itens"""

    def __init__(
        self,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
        lim_rec: int = SEGUNDOS_UM_DIA,
        nr_ajuste: int = 100,
    ) -> None:
        """Esta classe define o sistema de recomendação não personalizado de Recência
        com ajuste fixo

        Args:
            alias (str): alias do sistema de recomendação para o teste;
            n_recs (int, optional): nome do sistema. 
                Defaults to N_REC_JOA.
            n_tops (int, optional): numero de itens para recomendar. 
                Defaults to N_REC_JOA.
            rec_alvo (bool, optional): numero de itens para manter na memória.
                Defaults to False.
            lim_rec (int, optional): limiar de recencia. 
                Defaults to SEGUNDOS_UM_DIA.
            nr_ajuste (int, optional): Número de recomendações realizadas para fazer o reajuste.
                Defaults to 100.
        """
        nome = "Não Personalizado;Recência;Com Ajuste Fixo;"
        self.n_recs_ajuste = nr_ajuste
        self.n_recs_feitas = 0
        alias = (
            f"21-REC+RF_NR{n_recs}_NT{n_tops}"
            f"{'_A' if n_tops > n_recs else ''}{'_RA' if rec_alvo else ''}"
            f"_LR{recencia_to_str(lim_rec)}_AJ{nr_ajuste}"
        )
        super().__init__(nome, alias, n_recs, n_tops, rec_alvo, lim_rec)

    def get_parametros_especificos(self) -> str:
        return (
            f"lim_rec:{self.lim_recencia},"
            f"n_recs_reajuste: {self.n_recs_ajuste}"
        )

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        self.n_recs_feitas = 0
        super().ajustar(tempo_corrente, ctxt_test)

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        self.n_recs_feitas += 1
        if self.n_recs_feitas >= self.n_recs_ajuste:
            ctxt_test = ContextoTeste.get_instance()
            self.ajustar(acesso.ts_corrente, ctxt_test)

        return super().recomendar(acesso, ctxto_u)
