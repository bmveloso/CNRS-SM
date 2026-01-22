#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos recomendadores não-personalizados baseados em Popularidade"""

from typing import List, Generator
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.constantes import N_REC_JOA
from auxiliares.contexto_usuario import ContextoUsuario
from sistemas_de_recomendacao.sr12_np_pop_decaimento import SRPopularidadeDecaimento


class SRPopularidadeReajusteFixoDecaimento(SRPopularidadeDecaimento):
    """Classe do Sistema de Recomendação Não Personalizado Popularidade com Reajustes e Fator de
    Decaimento. Esta versão é ajustada tem tempos em tempos (reajuste a cada n_recs_ajuste
    recomendações) e com fator de decaimento aplicado a cada reajuste."""

    def __init__(
        self,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
        nr_ajuste: int = 100,
        decaimento: float = 0.1,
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
            decaimento (float, optional): Fator de decaimento para o reajuste da popularidade.
                Defaults to 0.1.
        """
        nome = "Não-Personalizado;Popularidade;Com Reajustes;Com Decaimento"
        self.n_recs_ajuste = nr_ajuste
        self.n_recs_feitas = 0
        alias = (
            f"13-POP_Dec+RF_NR{n_recs}_NT{n_tops}"
            f"{'_A' if n_tops>n_recs else ''}"
            f"{'_RA' if rec_alvo else ''}_FD{decaimento}_AJ{nr_ajuste}"
        )
        super().__init__(nome, alias, n_recs, n_tops, rec_alvo, decaimento)

    def get_parametros_especificos(self):
        return (
            f"nr_reajuste: {self.n_recs_ajuste}, "
            f"decaimento: {round(1 - self.fator_reajuste, 2)}"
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

    def start_recs(
        self, acesso: Acesso, ctxto_u: ContextoUsuario
    ) -> Generator[int, None, None]:
        self.n_recs_feitas += 1
        if self.n_recs_feitas >= self.n_recs_ajuste:
            ctxt_test = ContextoTeste.get_instance()
            self.ajustar(acesso.ts_corrente, ctxt_test)

        yield from super().start_recs(acesso, ctxto_u)
