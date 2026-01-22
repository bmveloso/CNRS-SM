#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Sistemas de Recomendação de Filtragem Híbrida 
baseados em Categoria e Coocorrencia."""

from typing import Dict, List
from heapq import nlargest
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class SRHCategoriaCoocorrencia(SistemaRecomendacao):
    """Classe que implementa a recomendação baseada em coocorrencia de itens por categoria

    Args:
        n_recs (int, optional): número de itens a recomendar. 
            Defaults to N_REC_JOA;
        n_tops (int, optional): número de itens a manter na memória. 
            Defaults to N_REC_JOA;
        rec_alvo (bool, optional): se permite recomendar o item alvo.
            Defaults to False;
        itens (Itens, optional): lista dos itens do jornal.
            Defaults to None, mas um valor válido deve ser instanciado.
    """

    def __init__(
        self,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
    ):
        nome = "Filtragem Híbrida;Monolítico;Categoria;Coocorrência"
        alias = (
            f"63-FHM+Coo_NR{n_recs}_NT{n_tops}"
            f"{'_A' if n_tops > n_recs else ''}{'_RA' if rec_alvo else ''}"
        )
        n_categs = ContextoTeste.get_instance().get_qtd_categorias()
        self.get_categ = ContextoTeste.get_instance().itens.get_categoria
        self.coocor_itens: List[Dict[int, int]] = [{} for _ in range(n_categs)]
        self.ultimo_item_por_usuario: Dict[int, int] = {}
        aleatorio = n_tops > n_recs
        p_e = f"n_cats:{n_categs}"
        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e)

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        item_alvo = acesso.id_item
        usuario_alvo = acesso.id_usuario
        s_coo_itens = self.coocor_itens
        s_ultimo_item_por_usuario = self.ultimo_item_por_usuario

        # contabilizando as coocorrencias
        if usuario_alvo in s_ultimo_item_por_usuario:
            ultimo_item = s_ultimo_item_por_usuario[usuario_alvo]
            cat_ultimo_item = self.get_categ(ultimo_item)
            if item_alvo in s_coo_itens[cat_ultimo_item]:
                s_coo_itens[cat_ultimo_item][item_alvo] += 1
            else:
                s_coo_itens[cat_ultimo_item][item_alvo] = 1

        s_ultimo_item_por_usuario[usuario_alvo] = item_alvo
        # se não houver proxima leitura vamos excluir da memoria a informação do acesso atual
        if ctxto_u.prox_item_id is None:
            del s_ultimo_item_por_usuario[usuario_alvo]

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        return

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        s_cooc_itens = self.coocor_itens
        # parte da recomendação de coocorrencia
        top_itens = []
        categ_alvo = acesso.categoria_item
        if len(s_cooc_itens[categ_alvo]) > 0:
            coocorencias = s_cooc_itens[categ_alvo]

            def get_pesos(item: int) -> int:
                return coocorencias.get(item, 0)

            top_itens = nlargest(self.n_tops, coocorencias, key=get_pesos)

        if self.aleatorio and len(top_itens) > self.n_recs:
            l_recs = self.escolha_aleatoria(top_itens, top_itens.index)
        else:
            l_recs = top_itens[:self.n_recs]

        return self.pos_proces_l_rec(acesso.id_item, l_recs)
