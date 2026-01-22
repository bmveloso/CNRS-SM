#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Sistemas de Recomendação de Filtragem Híbrida 
baseados em Categoria e Popularidade."""

from heapq import nlargest
from typing import Dict, List
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class SRHCategoriaPopular(SistemaRecomendacao):
    """Classe que implementa a recomendação baseada em popularidade de itens da mesma categoria"""

    def __init__(
        self,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
    ):
        nome = "Filtragem Híbrida;Monolítico;Categoria;Popularidade"
        alias = (
            f"61-FHM+Pop_NR{n_recs}_NT{n_tops}"
            f"{'_A' if n_tops > n_recs else ''}{'_RA' if rec_alvo else ''}"
        )
        n_categs = ContextoTeste.get_instance().get_qtd_categorias()
        self.n_categs = n_categs
        self.get_categoria = ContextoTeste.get_instance().itens.get_categoria
        # somente contagem de acessos na memoria
        self.memor_itens: List[Dict[int, int]] = [{} for _ in range(n_categs)]
        self.top_itens: List[List[int]] = [[] for _ in range(n_categs)]
        aleatorio = n_tops > n_recs
        p_e = f"n_cats:{self.n_categs}"
        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e)

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        item_alvo = acesso.id_item
        categoria = self.get_categoria(item_alvo)
        s_itens = self.memor_itens[categoria]
        s_itens[item_alvo] = 1 if item_alvo not in s_itens else s_itens[item_alvo] + 1

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        n_top_itens = self.n_tops
        # ordenação parcial para pegar somente os num_recs primeiros itens para recomendar
        self.top_itens = [
            nlargest(
                n_top_itens,
                itens_cat.keys(),
                key=lambda item: itens_cat.get(item, 0),
            )
            for itens_cat in self.memor_itens
        ]

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        categoria = acesso.categoria_item

        if self.aleatorio:

            def get_pesos(item: int) -> int:
                return self.memor_itens[categoria].get(item, 0)

            l_recs = self.escolha_aleatoria(
                self.top_itens[categoria],
                get_pesos,
            )
        else:
            l_recs = self.top_itens[categoria][: self.n_recs + 1]

        return self.pos_proces_l_rec(acesso.id_item, l_recs)
