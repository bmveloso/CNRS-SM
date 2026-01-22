#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Sistemas de Recomendação Básicos."""

from random import Random
from typing import List, Optional
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.itens import CatalogoItens
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class SRBase(SistemaRecomendacao):
    """Classe base para os sistemas de recomendação aleatório, nulo e gabarito."""

    def __init__(
        self, n_recs: int = 0, aleatorio: bool = False, gabarito: bool = False
    ) -> None:
        self.gabarito = gabarito
        if gabarito:
            nome = "Baseline;Gabarito;;"
            alias = "01-GABARITO_NR1"
            n_recs = 1
        elif aleatorio:
            nome = "Não Personalizado;Aleatorio;;"
            alias = "02-ALEATORIO_NR4"
            self.itens: CatalogoItens = ContextoTeste.get_instance().itens
            self.random = Random()
            self.random.seed(1)
        else:
            nome = "Baseline;Nulo;;"
            alias = "03-NULO_NR0"
            n_recs = 0
        self.top_itens = []
        super().__init__(nome, alias, n_recs, 0, aleatorio)

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        return

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        if self.aleatorio:
            self.top_itens = self.random.sample(
                list(self.itens.d_itens.keys()),
                min(len(self.itens.d_itens), self.n_recs * 1_000),
                # n_recs * 10k --> 100K itens
            )
        return

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        if self.gabarito:
            item_seguinte = ctxto_u.prox_item_id
            if item_seguinte is not None:
                return [item_seguinte]
        if self.aleatorio:
            if not self.top_itens:
                self.ajustar(None, None)  # type: ignore

            n = min(self.n_recs, len(self.top_itens))
            l_recs = self.top_itens[-n:]
            del self.top_itens[-n:]  # Removendo os elementos usados
            return self.pos_proces_l_rec(acesso.id_item, l_recs)
        return []
