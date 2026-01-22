#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação DCG médio."""

from math import log
from typing import Dict, List
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_uteis import div_safe
from metricas_avalicao.unitarias.ma_intermediaria import MAIntermediaria
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao, iterator_chaves


class MeanDCG(MAIntermediaria):
    """Classe que define a métrica Mean DCG, que avalia a média do DCG dos ranks"""

    def __init__(self, sis_recs: List[SistemaRecomendacao], k_max: int) -> None:
        """Método construtor da métrica Mean DCG

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas.
        """
        n_recs: Dict[int, int] = {}  # numero de recomendações
        sum_dcg: Dict[int, List[float]] = {}  # soma dos DCG por srs e k

        for chave in iterator_chaves(sis_recs):
            n_recs[chave] = 0
            sum_dcg[chave] = [0 for _ in range(k_max)]

        self.n_recs = n_recs
        self.sum_dcg = sum_dcg
        self.mean_dcg: Dict[int, List[float]] = {}
        super().__init__("Mean Discounted Cumulative Gain", "Acurácia de Posição",
                         "Média de Acertos por posição na lista", k_max)

    def contabilizar(self, sis_rec: SistemaRecomendacao, l_recs: List[int],
                     acesso: Acesso, ctxto_u: ContextoUsuario,
                     ctxto_teste: ContextoTeste) -> None:
        chave = sis_rec.get_chave()
        self.n_recs[chave] += 1

        proximo_item = ctxto_u.prox_item_id
        if proximo_item in l_recs:
            index_click = l_recs.index(proximo_item)
            dcg = 1.0 / log(index_click + 2, 2)
            for k in range(index_click, self.k_max):
                self.sum_dcg[chave][k] += dcg

    def final_sessao(self, sis_recs: List[SistemaRecomendacao],
                     acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        # for chave in iterator_chaves(sis_recs):
        #    self.n_recs[chave] += 1
        return

    def avaliar(
        self, sis_recs: List[SistemaRecomendacao], ctxto_teste: ContextoTeste
    ) -> None:
        sumdcg = self.sum_dcg
        nrecs = self.n_recs
        mdcg = self.mean_dcg
        kmax = self.k_max

        for x in iterator_chaves(sis_recs):
            mdcg[x] = [div_safe(sumdcg[x][k], nrecs[x]) for k in range(kmax)]

    def resetar(self):
        self.mean_dcg = {}
        for chave, sum_dcg in self.sum_dcg.items():
            for k in range(self.k_max):
                sum_dcg[k] = 0
                self.n_recs[chave] = 0

    def get_cabecalho(self) -> str:
        return ";".join([f"mDCG@{k+1}" for k in range(self.k_max)])

    def get_resultados(self, chave_sr: int) -> str:
        mean_dcg = self.mean_dcg[chave_sr]
        k_max = self.k_max
        return ";".join([f"{mean_dcg[k]:.5f}" for k in range(k_max)])
