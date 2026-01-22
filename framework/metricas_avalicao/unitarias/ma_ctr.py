#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação CTR."""

from typing import Dict, List
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_uteis import div_safe
from metricas_avalicao.unitarias.ma_intermediaria import MAIntermediaria
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao, iterator_chaves


class CTR(MAIntermediaria):
    """Classe que define a métrica CTR, 
    que avalia a taxa de cliques de um sistema de recomendação."""

    def __init__(self, sis_recs: List[SistemaRecomendacao], k_max: int) -> None:
        """Método construtor da métrica CTR

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas.
        """
        impres: Dict[int, List[int]] = {}  # numero de impressões
        clicks: Dict[int, List[int]] = {}  # numero de clicks

        for chave in iterator_chaves(sis_recs):
            impres[chave] = [0 for _ in range(k_max)]
            clicks[chave] = [0 for _ in range(k_max)]

        self.impres = impres
        self.clicks = clicks
        self.ctr: Dict[int, List[float]] = {}
        super().__init__("Click-Through Rate", "Acurácia de Predição",
                         "Engajamento médio por item na lista", k_max)

    def contabilizar(self, sis_rec: SistemaRecomendacao, l_recs: List[int],
                     acesso: Acesso, ctxto_u: ContextoUsuario,
                     ctxto_teste: ContextoTeste) -> None:
        chave = sis_rec.get_chave()
        proximo_item = ctxto_u.prox_item_id

        if proximo_item in l_recs:
            for k in range(l_recs.index(proximo_item), self.k_max):
                self.clicks[chave][k] += 1

        for k in range(self.k_max):
            self.impres[chave][k] += (k+1)

    def final_sessao(self, sis_recs: List[SistemaRecomendacao],
                     acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        # Em teoria, teremos uma recomendação a mais que não será clicada de forma nenhuma
        for chave in iterator_chaves(sis_recs):
            for k in range(self.k_max):
                self.impres[chave][k] += (k+1)

    def avaliar(
        self, sis_recs: List[SistemaRecomendacao], ctxto_teste: ContextoTeste
    ) -> None:
        clicks = self.clicks
        impr = self.impres
        ctr = self.ctr
        kmax = self.k_max

        for x in iterator_chaves(sis_recs):
            ctr[x] = [div_safe(clicks[x][k], impr[x][k]) for k in range(kmax)]

    def resetar(self):
        for chave, impres in self.impres.items():
            for k in range(self.k_max):
                self.clicks[chave][k] = 0
                impres[k] = 0

    def get_cabecalho(self) -> str:
        return ";".join([f"CTRg@{k+1}" for k in range(self.k_max)])

    def get_resultados(self, chave_sr: int) -> str:
        ctr = self.ctr[chave_sr]
        kmax = self.k_max
        return ";".join([f"{ctr[k]:.5f}" for k in range(kmax)])
