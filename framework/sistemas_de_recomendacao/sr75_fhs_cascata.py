#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Sistemas de Recomendação de Filtragem Híbrida Sequêncial 
baseado em hibridização das recomendações em cascata."""

from typing import List
from auxiliares.acesso import Acesso
from auxiliares.contexto_usuario import ContextoUsuario
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao
from sistemas_de_recomendacao.sr70_f_hibrida import SRHibrido


class SRHSequencialCascata(SRHibrido):
    """
    Classe que implementa um sistema de recomendação híbrido sequencial em cascata.
    DEVEMOS TER UM VALOR DE NUMERO DE ITENS PARA RECOMENDAR PARA CADA SISTEMA DE RECOMENDAÇÃO
    E ESSES VALORES DEVE IR DECAINDO ATÉ O N_REC_JOA, EXEMPLO PARA 3 SISTEMAS EM CASCATA:
    POP(N_RECS=100*N_REC_JOA) >> REC(N_RECS=10*N_REC_JOA) >> COO(N_RECS=N_REC_JOA)

    Args:
        alias (str): alias do sistema de recomendação
        SRs (List[SistemaRecomendacao]): lista de sistemas de recomendação primários,
        n_recs (int, optional): número de itens a recomendar. Defaults to N_REC_JOA;
        rec_alvo (bool, optional): se permite recomendar o item alvo. Defaults to False.
    """

    def __init__(
        self,
        alias: str,
        SRs: List[SistemaRecomendacao],
        n_recs: int,
        rec_alvo: bool = False,

    ):

        for sr_1, sr_2 in zip(SRs[:-1], SRs[1:]):
            n_recs_1 = sr_1.n_recs
            n_recs_2 = sr_2.n_recs
            assert n_recs_1 >= n_recs_2, (
                "Os números de itens para recomendar devem seguir uma ordem "
                "constante ou decrescente. Foi encontrado valor crescente: "
                f"{n_recs_1}<{n_recs_2} entre os SRs:{sr_1.nome} e {sr_2.nome}"
            )

            assert n_recs_1 >= n_recs, (
                "Os números de itens para recomendar devem ser maior ou igual"
                " ao número final para recomendar. Erro encontrado: "
                f"{n_recs_1}<{n_recs} no SR:{sr_1.nome}"
            )
        assert SRs[-1].n_recs >= n_recs, (
            "Os números de itens para recomendar devem ser maior ou igual"
            " ao número final para recomendar. Erro encontrado: "
            f"{SRs[-1].n_recs}<{n_recs} no SR:{SRs[-1].nome}"
        )

        nome = "Filtragem Híbrida;Sequencial;Cascata;"
        super().__init__(nome, alias, SRs, n_recs, n_recs, False, rec_alvo)

    def get_parametros_especificos(self):
        return f"SRs:[{', '.join(map(lambda sr: sr.alias, self.sis_recs))}]"

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        item_alvo = acesso.id_item
        s_sis_recs = self.sis_recs

        l_recs = s_sis_recs[0].recomendar(acesso, ctxto_u)

        for sis_rec in s_sis_recs[1:]:
            # i é o item_id de cada recomendação
            l_recs = [
                item for item in sis_rec.recomendar(acesso, ctxto_u)
                if item in l_recs
            ]

        return self.pos_proces_l_rec(item_alvo, l_recs)
