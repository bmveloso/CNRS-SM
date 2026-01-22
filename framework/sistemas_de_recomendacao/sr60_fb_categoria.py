#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Sistemas de Recomendação de Filtragem Híbrida 
baseados em Categoria e Popularidade."""

from copy import deepcopy
from typing import List
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class SRFBCategoria(SistemaRecomendacao):
    """Classe que implementa sistema de recomendação baseado em categoria de itens.
    Essa implementação aceita um sistema de recomendação base para geração das cópias por 
    categoria."""

    def __init__(
        self,
        sr_base: SistemaRecomendacao,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
    ):
        nome_base = sr_base.nome.replace(";", ",")
        nome = f"Filtragem Híbrida;Paramétrica;Categoria;{nome_base}"
        alias = f"60-FBCat+{sr_base.alias[3:]}"

        n_categs = ContextoTeste.get_instance().get_qtd_categorias()
        self.n_categs = n_categs
        self.sr_categoria = [deepcopy(sr_base) for _ in range(n_categs)]

        aleatorio = n_tops > n_recs
        p_e = f"n_categs:{self.n_categs}"
        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e)

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        categoria = acesso.categoria_item
        self.sr_categoria[categoria].acumular(acesso, ctxto_u)

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        for sr in self.sr_categoria:
            sr.ajustar(tempo_corrente, ctxt_test)

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        categoria = acesso.categoria_item
        l_recs = self.sr_categoria[categoria].recomendar(acesso, ctxto_u)

        return self.pos_proces_l_rec(acesso.id_item, l_recs)
