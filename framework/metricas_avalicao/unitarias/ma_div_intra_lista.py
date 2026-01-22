#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Diversidade por Dissimilaridade Intra Lista (ILD)."""


from typing import List
from collections import defaultdict
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_uteis import div_safe
from metricas_avalicao.unitarias.ma_intermediaria import MAIntermediaria
from sistemas_de_recomendacao.sistema_recomendacao import (
    SistemaRecomendacao,
    iterator_chaves,
)


class ILD(MAIntermediaria):
    """Classe que define a métrica ILD (Diversidade por Dissimilaridade Intra Lista)"""

    def __init__(
        self, sis_recs: List[SistemaRecomendacao], k_max: int, modo: int
    ) -> None:
        """Método construtor da métrica ILD

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas;
            modo (int): modo de cálculo da dissimilaridade (0=Cosine, 1=Euclidean, 2=Jaccard, 3=Manhattan).
        """
        itens = ContextoTeste.get_instance().itens
        self.func, self.f_sim = {
            0: ("cos", itens.similaridade_cosseno),
            1: ("euc", itens.similaridade_euclidiana),
            2: ("jac", itens.similaridade_jaccard),
            3: ("man", itens.similaridade_manhattan),
        }.get(modo, ("cos", itens.similaridade_cosseno))
        super().__init__(
            f"ILD{self.func}: Inter-List Diversity By Dissimilarity of {self.func}",
            "Diversidade nas listas",
            "Diversidade por Dissimilaridade dentro das Listas",
            k_max,
        )

        self.soma_dis = defaultdict(self.default_list_float_zeros)
        self.num_dis = defaultdict(self.default_list_int_zeros)
        self.ild = defaultdict(self.default_list_menos_um)
        self.sim_cache = {}

    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        soma_dis_chave = self.soma_dis[chave_sr]
        num_dis_chave = self.num_dis[chave_sr]
        f_sim = self.f_sim

        for k in range(1, len(l_recs)):
            item1 = l_recs[k]

            for item2 in l_recs[:k]:
                key = (item1, item2) if item1 < item2 else (item2, item1)
                if key not in self.sim_cache:
                    self.sim_cache[key] = min(f_sim(item1, item2), 1.0)
                dissim = 1.0 - self.sim_cache[key]
                for i in range(k, self.k_max):
                    soma_dis_chave[i] += dissim
                    num_dis_chave[i] += 1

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
        kmax = self.k_max
        for chave in iterator_chaves(sis_recs):
            for k in range(kmax):
                self.ild[chave][k] = div_safe(
                    self.soma_dis[chave][k], self.num_dis[chave][k]
                )

    def resetar(self):
        """Reinicializa as métricas de diversidade."""
        self.soma_dis.clear()
        self.num_dis.clear()
        self.ild.clear()
        # self.sim_cache.clear(), limpar caso rode em PC com pouca memória

    def get_cabecalho(self) -> str:
        return ";".join(f"ILD{self.func}@{k+1}" for k in range(self.k_max))

    def get_resultados(self, chave_sr: int) -> str:
        return ";".join(f"{v:.5f}" if v > 0 else "" for v in self.ild[chave_sr])
