#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Sistemas de Recomendação de Filtragem Híbrida 
baseados em Categoria e Recencia."""

from typing import Dict, List
from heapq import nlargest
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA, SEGUNDOS_UM_DIA
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class SRHCategoriaRecente(SistemaRecomendacao):
    """
    Classe que implementa a recomendação baseada em itens recentes na mesma categoria

    Args:
        n_recs (int, optional): número de itens a recomendar. 
            Defaults to N_REC_JOA;
        n_tops (int, optional): número de itens a manter na memória. 
            Defaults to N_REC_JOA;
        rec_alvo (bool, optional): se permite recomendar o item alvo.
            Defaults to False;
        itens (Itens, optional): lista dos itens do jornal.
            Defaults to None, mas um valor válido deve ser instanciado;
        lim_rec (int, optional): limite de tempo para considerar um item recente. 
            Defaults to SEGUNDOS_UM_DIA;
    """

    def __init__(
        self,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
        lim_rec: int = SEGUNDOS_UM_DIA
    ):
        nome = "Filtragem Híbrida;Monolítico;Categoria;Recência"
        alias = (
            f"62-FHM+Rec_NR{n_recs}_NT{n_tops}"
            f"{'_A' if n_tops > n_recs else ''}{'_RA' if rec_alvo else ''}"
        )
        self.n_categs = ContextoTeste.get_instance().get_qtd_categorias()
        self.get_categoria = ContextoTeste.get_instance().itens.get_categoria
        # somente contagem de acessos na memoria
        self.memor_itens: List[Dict[int, int]] = [
            {} for _ in range(self.n_categs)]
        self.lim_rec = lim_rec
        self.top_itens: List[List[int]] = [[] for _ in range(self.n_categs)]
        aleatorio = n_tops > n_recs
        p_e = f"lim_rec:{self.lim_rec}, n_categs:{self.n_categs}"
        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e)

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        item_alvo = acesso.id_item
        categoria = self.get_categoria(item_alvo)
        s_itens = self.memor_itens[categoria]
        # pq não adicionar somente os itens recentes? Ao invés de todos?
        # Problema inicial de como acumular antes do primeiro ajuste
        s_itens[item_alvo] = 1 if item_alvo not in s_itens else s_itens[item_alvo] + 1

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        s_categoria_itens = self.memor_itens
        n_categs = self.n_categs
        get_categ = self.get_categoria
        itens_recentes = [[] for _ in range(n_categs)]

        for item in ctxt_test.itens.get_itens_janela_tempo(
            tempo_corrente - self.lim_rec, tempo_corrente
        ):
            categoria = get_categ(item)
            itens_recentes[categoria].append(item)

        n_top_itens = self.n_tops
        self.top_itens = []  # reiniciando a lista
        s_top_itens_append = self.top_itens.append
        for categoria in range(n_categs):
            itens_nao_recentes = set(s_categoria_itens[categoria].keys())
            remove_item_recentes_lista_nao_recentes = itens_nao_recentes.remove
            for item in itens_recentes[categoria]:
                if item in itens_nao_recentes:
                    remove_item_recentes_lista_nao_recentes(item)
                else:
                    s_categoria_itens[categoria][item] = 0
            # remover os itens restantes que já não são mais recentes
            for item in itens_nao_recentes:
                del s_categoria_itens[categoria][item]
            # ordenação parcial para pegar somente os n_tops primeiros itens para recomendar
            s_top_itens_append(
                nlargest(
                    n_top_itens,
                    s_categoria_itens[categoria].keys(),
                    key=lambda item: s_categoria_itens[categoria].get(item, 0),
                )
            )

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        if self.get_categoria is None:
            self.get_categoria = ContextoTeste.get_instance().itens.get_categoria
        categoria = acesso.categoria_item

        if self.aleatorio:

            def get_pesos(item: int) -> int:
                return self.memor_itens[categoria].get(item, 0)

            l_recs = self.escolha_aleatoria(
                self.top_itens[categoria],
                get_pesos,
            )
        else:
            l_recs = self.top_itens[categoria][:self.n_recs]

        return self.pos_proces_l_rec(acesso.id_item, l_recs)
