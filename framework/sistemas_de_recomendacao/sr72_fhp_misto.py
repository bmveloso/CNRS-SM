#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Sistemas de Recomendação de Filtragem Híbrida Paralela 
baseado em hibridização das recomendações de forma mista."""

from typing import List
from auxiliares.acesso import Acesso
from auxiliares.constantes import N_REC_JOA
from auxiliares.contexto_usuario import ContextoUsuario
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao
from sistemas_de_recomendacao.sr70_f_hibrida import SRHibrido


class SRHParaleloMisto(SRHibrido):
    """
    Classe que representa um sistema de recomendação híbrido paralelo misto.
    A lista de recomendação vem de uma combinação das listas de recomendação 
    dos sistemas de recomendação primários, segundo a cota de cada um.

    Args:
        alias (str): alias do sistema de recomendação
        SRs (List[SistemaRecomendacao]): lista de sistemas de recomendação primários;
        cotas (List[int]): lista das cotas de cada sistema de recomendação primário;
        n_recs (int, optional): número de itens a recomendar. Defaults to N_REC_JOA;
        n_tops (int, optional): número de itens a manter na memória. Defaults to N_REC_JOA;
        rec_alvo (bool, optional): se permite recomendar o item alvo. Defaults to False.
    """

    def __init__(
        self,
        alias: str,
        SRs: List[SistemaRecomendacao],
        cotas: List[int],
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
    ):
        assert len(SRs) == len(cotas), (
            "A quantidade de Sistemas de Recomendacao deve ser igual à "
            f"quantidade de cotas :: {len(SRs)} <> {len(cotas)}"
        )
        assert sum(cotas) == n_recs, (
            "A soma das cotas deve ser igual ao número de itens a recomendar"
            f":: {sum(cotas)} <> {n_recs}"
        )

        self.cotas = cotas
        nome = "Filtragem Híbrida;Paralela;Misto;"
        super().__init__(nome, alias, SRs, n_recs, n_tops, False, rec_alvo)

    def get_parametros_especificos(self):
        return (
            f"SRs:[{', '.join(map(lambda sr: sr.alias, self.sis_recs))}]"
            f", cotas:{str(self.cotas)}"
        )

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        item_alvo = acesso.id_item
        listas_recs = [sr.recomendar(acesso, ctxto_u) for sr in self.sis_recs]

        l_rec_1 = listas_recs[0]
        s_cotas = self.cotas
        cota_1 = s_cotas[0]
        l_recs = l_rec_1[:cota_1]
        nao_adicionados = l_rec_1[cota_1:]

        l_rec_append = l_recs.append

        # os itens dos DEMAIS sistema de recomendação
        for i, l_rec_i in enumerate(listas_recs[1:], start=1):
            cota_i = s_cotas[i]
            num = 0
            k = 0
            for item in l_rec_i:
                k += 1
                if item not in l_recs:
                    l_rec_append(item)
                    num += 1
                if num >= cota_i:
                    break
            nao_adicionados.extend(l_rec_i[k:])

        s_n_recs = self.get_num_recs_avaliar()
        if len(l_recs) >= s_n_recs:
            return self.pos_proces_l_rec(item_alvo, l_recs)

        # caso algum dos sistemas falhe na adição, e ainda haja espaço na lista de recomendação:
        # tentar adicionar os itens não adicionados, segundo a ordem das recomendações
        # e sem adicionar itens repetidos ou adicionar mais itens que o permitido.
        for item in nao_adicionados:
            if item not in l_recs:
                l_rec_append(item)
                if len(l_recs) >= s_n_recs:
                    return self.pos_proces_l_rec(item_alvo, l_recs)

        return self.pos_proces_l_rec(item_alvo, l_recs)
