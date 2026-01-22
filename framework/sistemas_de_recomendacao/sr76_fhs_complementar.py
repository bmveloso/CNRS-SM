#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Sistemas de Recomendação de Filtragem Híbrida Sequêncial
baseado em hibridização das recomendações de forma complementar."""

from typing import List, Generator
from auxiliares.acesso import Acesso
from auxiliares.constantes import N_REC_JOA
from auxiliares.contexto_usuario import ContextoUsuario
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao
from sistemas_de_recomendacao.sr70_f_hibrida import SRHibrido


class SRHSequencialComplementar(SRHibrido):
    """
    Classe que implementa um sistema de recomendação híbrido sequencial complementar.
    A RECOMENDAÇÃO DO PRIMEIRO SISTEMA É COMPLEMENTADA PELOS ITENS DO SEGUNDO RECOMENDADOR,
    CASO AINDA NÃO TENHA COMPLETADO O TOTAL PARA RECOMENDAR, O RESTANTE FALTANTE É COMPLETADO PELOS
    ITENS DO TERCEIRO E ASSIM VAI ATÉ O ÚLTIMO SISTEMAS LISTADO. SOMENTE ITENS NÃO REPETIDOS E
    DENTRO DOS N_RECS DE CADA SISTEMA

    Args:
        alias (str): alias do sistema de recomendação
        SRs (List[SistemaRecomendacao]): lista de sistemas de recomendação primários,
        n_recs (int, optional): número de itens a recomendar. Defaults to N_REC_JOA;
        n_tops (int, optional): número de itens a manter na memória. Defaults to N_REC_JOA;
        rec_alvo (bool, optional): se permite recomendar o item alvo. Defaults to False.
    """

    def __init__(
        self,
        alias: str,
        SRs: List[SistemaRecomendacao],
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
    ):
        nome = "Filtragem Híbrida;Sequencial;Complementar;"
        super().__init__(nome, alias, SRs, n_recs, n_tops, False, rec_alvo)

    def get_parametros_especificos(self):
        return f"SRs:[{', '.join(map(lambda sr: sr.alias, self.sis_recs))}]"

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        s_sis_recs = self.sis_recs

        s_n_recs = self.get_num_recs_avaliar()

        l_rec = s_sis_recs[0].recomendar(acesso, ctxto_u)
        if len(l_rec) >= s_n_recs:
            return l_rec
        l_rec_append = l_rec.append

        for sis_rec in s_sis_recs[1:]:
            l_rec_2 = sis_rec.recomendar(acesso, ctxto_u)
            for item in l_rec_2:
                if item not in l_rec:
                    l_rec_append(item)
                    if len(l_rec) >= s_n_recs:
                        return l_rec

        return l_rec

    def start_recs(
        self, acesso: Acesso, ctxto_u: ContextoUsuario
    ) -> Generator[int, None, None]:
        """Gera recomendações de forma sequencial, utilizando o método start_recs
        de cada sistema de recomendação"""

        recomendados = set()

        for sis_rec in self.sis_recs:
            for item in sis_rec.start_recs(acesso, ctxto_u):
                if item not in recomendados:
                    recomendados.add(item)
                    yield item
