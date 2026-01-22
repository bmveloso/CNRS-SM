#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Sistemas de Recomendação de Filtragem Híbrida Paralela 
baseado em hibridização das recomendações de forma aleatórias."""

from random import shuffle
from typing import List
from auxiliares.acesso import Acesso
from auxiliares.constantes import N_REC_JOA
from auxiliares.contexto_usuario import ContextoUsuario
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao
from sistemas_de_recomendacao.sr70_f_hibrida import SRHibrido


class SRHParaleloAleatorio(SRHibrido):
    """
    Classe que representa um sistema de recomendação híbrido paralelo aleatório.
    A lista de recomendação vem de itens sorteados aleatoriamente da combinação das 
    listas de recomendação dos sistemas de recomendação primários.

    Args:
        alias (str): alias do sistema de recomendação
        SRs (List[SistemaRecomendacao]): lista de sistemas de recomendação primários;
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
        rec_alvo: bool = False
    ):
        nome = "Filtragem Híbrida;Paralela;Aleatória;"
        super().__init__(nome, alias, SRs, n_recs, n_tops, True, rec_alvo)

    def get_parametros_especificos(self):
        return f"SRs:[{', '.join(map(lambda sr: sr.alias, self.sis_recs))}]"

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        item_alvo = acesso.id_item
        n_tops = self.n_tops
        l_recs = []
        for sr in self.sis_recs:
            l_recs.extend(sr.recomendar(acesso, ctxto_u))
        # embaralhando os itens
        shuffle(l_recs)
        set_recs = set()
        # pegandos somente a quantidade de itens que queremos
        while len(set_recs) < n_tops and len(l_recs) > 0:
            item = l_recs.pop()
            set_recs.add(item)
        return self.pos_proces_l_rec(item_alvo, list(set_recs))
