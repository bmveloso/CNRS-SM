#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação Mean Reciprocal Rank"""

from typing import List
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_uteis import div_safe
from metricas_avalicao.unitarias.ma_intermediaria import MAIntermediaria
from sistemas_de_recomendacao.sistema_recomendacao import (
    SistemaRecomendacao,
    iterator_chaves,
)


class MRR(MAIntermediaria):
    """Classe que define a Média dos Reciprocals Ranks de várias consultas.
    Reciprocals Ranks é a inversa da posição do item relevante na lista recomendada.
    Item relevante é o item que o usuário clicou em seguida.
    Caso não haja item relevante, o valor é 0.
    """

    def __init__(self, sis_recs: List[SistemaRecomendacao], k_max: int) -> None:
        """Método construtor da métrica HR

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas.
        """
        chaves = list(iterator_chaves(sis_recs))
        self.sum_rr = {chave: [0.0] * k_max for chave in chaves}
        self.n_recs = {chave: 0 for chave in chaves}
        self.mrr = {chave: [-1.0] * k_max for chave in chaves}

        super().__init__(
            "MRR: Mean Reciprocal Rank",
            "Acurácia de Posição",
            "Posição média reciproco dos itens relevantes",
            k_max,
        )

    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        proximo_item = ctxto_u.prox_item_id
        sum_rr = self.sum_rr[chave_sr]

        self.n_recs[chave_sr] += 1
        if proximo_item not in l_recs:
            return

        index_click = l_recs.index(proximo_item)
        rr = 1.0 / (index_click + 1)

        for k in range(index_click, self.k_max):
            sum_rr[k] += rr

    def final_sessao(
        self,
        sis_recs: List[SistemaRecomendacao],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        return  # não precisa calcular nada

    def avaliar(
        self, sis_recs: List[SistemaRecomendacao], ctxto_teste: ContextoTeste
    ) -> None:
        k_max = self.k_max
        for chave_sr in iterator_chaves(sis_recs):
            sum_rr = self.sum_rr[chave_sr]
            n_recs = self.n_recs[chave_sr]
            mrr = self.mrr[chave_sr]
            for k in range(k_max):
                mrr[k] = div_safe(sum_rr[k], n_recs)

    def resetar(self):
        k_max = self.k_max
        for chave in self.n_recs:
            self.sum_rr[chave] = [0.0] * k_max
            self.n_recs[chave] = 0
            self.mrr[chave] = [-1.0] * k_max

    def get_cabecalho(self) -> str:
        return ";".join(f"MRRr@{k+1}" for k in range(self.k_max))

    def get_resultados(self, chave_sr: int) -> str:
        return ";".join(f"{v:.5f}" if v >= 0 else "" for v in self.mrr[chave_sr])
