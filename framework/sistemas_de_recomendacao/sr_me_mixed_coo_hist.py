#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos sistemas de recomendações que utilizam os modelos estocásticos
como pré-filtro para as recomendações"""

from collections import defaultdict
from copy import deepcopy
from heapq import nlargest
from operator import itemgetter
from typing import Dict, List
from auxiliares.acesso import Acesso
from auxiliares.constantes import N_REC_JOA
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao
from modelos_estocasticos.modelo_estocastico import ModeloEstocastico


def nested_dict():
    """Cria um dicionário aninhado para armazenar coocorrências de itens."""
    return defaultdict(lambda: defaultdict(int))


class SRMEMixedCooHist(SistemaRecomendacao):
    """
    Classe do sistema de recomendação que utiliza modelo estocástico de forma mista
    para filtrar as sugestões de itens a serem recomendados, implementanda para Coocorrência.
    """

    def __init__(
        self,
        modelo_estocastico: ModeloEstocastico,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
    ) -> None:
        """Esta classe define o sistema de recomendação que utiliza modelo estocástico de forma
        mista para filtrar as sugestões de itens a serem recomendados.

        Args:
            modelo (ModeloEstocastico): modelo estocástico a ser utilizado
            n_recs (int, optional): número de recomendações a serem feitas. Defaults to
                10.
            n_tops (int, optional): número de itens a serem retornados. Defaults to
                10.
            rec_alvo (bool, optional): se True, o sistema recomenda o item alvo. Defaults to
                False.
        """
        # Dict[int, Dict[int, Dict[int, int]]]
        self.cooc_temp = defaultdict(nested_dict)
        self.cooc_ajustada: Dict[int, Dict[int, Dict[int, int]]] = {}
        self.ultimo_item_por_usuario: Dict[int, int] = {}

        self.mod_est = deepcopy(modelo_estocastico)
        ctx_test = ContextoTeste.get_instance()
        self.hist_categ_usuario: Dict[int, List[int]] = ctx_test.hist_categ_usuario

        p_e = f"ME:{modelo_estocastico.nome}"
        aleatorio = n_tops > n_recs
        nome: str = (
            "Filtragem Colaborativa;Modelo;Coocorrência;Ajuste Periódico+MixedME"
        )
        alias = (
            f"32-COO_AP_NR{n_recs}_NT{n_tops}{'_A' if aleatorio else ''}"
            f"{'_RA' if rec_alvo else ''}_{modelo_estocastico.sigla}_Mixed"
        )

        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e)

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        item_post = acesso.id_item
        categ_post = acesso.categoria_item
        usuario = acesso.id_usuario

        if usuario in self.ultimo_item_por_usuario:
            item_prev = self.ultimo_item_por_usuario[usuario]
            self.cooc_temp[item_prev][categ_post][item_post] += 1

        self.ultimo_item_por_usuario[usuario] = item_post

        if ctxto_u.prox_item_id is None:
            del self.ultimo_item_por_usuario[usuario]

        historico = self.hist_categ_usuario.get(usuario, [])
        self.mod_est.count_acesso(historico, len(historico), categ_post)

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        self.cooc_ajustada = {
            item_ant: {categ: dict(itens) for categ, itens in por_cat.items()}
            for item_ant, por_cat in self.cooc_temp.items()
        }
        self.mod_est.fit()

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        item_alvo = acesso.id_item
        cooc_por_categoria = self.cooc_ajustada.get(acesso.id_item)
        if not cooc_por_categoria:
            return []

        historico = self.hist_categ_usuario.get(acesso.id_usuario, [])
        probs = self.mod_est.get_probabilidades([*historico, acesso.categoria_item])

        scores = defaultdict(float)

        for categoria, coocs_cat in cooc_por_categoria.items():
            prob_cat = probs[categoria]
            for item_id, contagem in coocs_cat.items():
                scores[item_id] += contagem * prob_cat

        if not scores:
            return []

        top_itens = nlargest(self.n_tops, scores.items(), key=itemgetter(1))
        return self.pos_proces_l_rec(item_alvo, [item_id for item_id, _ in top_itens])
