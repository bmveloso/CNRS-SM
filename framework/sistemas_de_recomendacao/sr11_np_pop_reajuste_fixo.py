#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos recomendadores não-personalizados baseados em Popularidade"""

from typing import List
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.constantes import N_REC_JOA
from auxiliares.contexto_usuario import ContextoUsuario
from sistemas_de_recomendacao.sr10_np_popularidade import SRPopularidade


class SRPopularidadeReajusteFixo(SRPopularidade):
    """Classe do Sistema de Recomendação Não Personalizado Popularidade com Reajustes.
    Esta versão é ajustada tem tempos em tempos (reajuste a cada n_recs_ajuste recomendações)"""

    def __init__(
        self,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
        nr_ajuste: int = 100,
    ) -> None:
        """Esta classe inicializa o Sistema de Recomendação Não-Personalizado de Popularidade
        com Reajuste Fixo pelo número de recomendações feitas.

        Args:
            n_recs (int, optional): Número de itens para recomendar. 
                Defaults to N_REC_JOA.
            n_tops (int, optional): Número de itens para manter na memória. 
                Defaults to N_REC_JOA.
            rec_alvo (bool, optional): Permitir recomendar o próprio item alvo. 
                Defaults to False.
            nr_ajuste (int, optional): Número de recomendações realizadas para fazer o reajuste.
                Defaults to 100.
        """
        nome = "Não-Personalizado;Popularidade;Com Reajustes;Sem Decaimento"
        self.n_recs_ajuste = nr_ajuste
        self.n_recs_feitas = 0
        alias = (
            f"11-POP_RF_NR{n_recs}_NT{n_tops}"
            f"{'_A' if n_tops>n_recs else ''}"
            f"{'_RA' if rec_alvo else ''}_AJ{nr_ajuste}"
        )
        super().__init__(nome, alias, n_recs, n_tops, rec_alvo)

    def get_parametros_especificos(self):
        return f"n_recs_reajuste: {self.n_recs_ajuste}"

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        self.n_recs_feitas = 0
        super().ajustar(tempo_corrente, ctxt_test)

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        self.n_recs_feitas += 1
        if self.n_recs_feitas >= self.n_recs_ajuste:
            ctxt_test = ContextoTeste.get_instance()
            self.ajustar(acesso.ts_corrente, ctxt_test)

        return super().recomendar(acesso, ctxto_u)
