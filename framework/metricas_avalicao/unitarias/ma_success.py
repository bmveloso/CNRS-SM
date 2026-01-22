#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação de Acurácia Success."""

from itertools import accumulate, islice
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


class Success(MAIntermediaria):
    """Classe que define a métrica Success,
    que avalia a acurácia de predição de um sistema de recomendação."""

    def __init__(self, sis_recs: List[SistemaRecomendacao], k_max: int) -> None:
        """Método construtor da métrica Success

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas.
        """
        chaves = list(iterator_chaves(sis_recs))
        self.n_recs = {chave: 0 for chave in chaves}
        self.clicks = {chave: [0] * k_max for chave in chaves}
        self.success = {chave: [-1.0] * k_max for chave in chaves}

        super().__init__(
            "S: Success",
            "Acurácia de predição por recomendação",
            "Acertos das listas de recomendações",
            k_max,
        )

    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        self.n_recs[chave_sr] += 1
        proximo_item = ctxto_u.prox_item_id

        if proximo_item not in l_recs:
            return
        k = l_recs.index(proximo_item)
        # salvando pontualmente, acumular depois
        self.clicks[chave_sr][k] += 1

    def final_sessao(
        self,
        sis_recs: List[SistemaRecomendacao],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        return

    def avaliar(
        self, sis_recs: List[SistemaRecomendacao], ctxto_teste: ContextoTeste
    ) -> None:

        for chave_sr in iterator_chaves(sis_recs):
            n_recs_sr = self.n_recs[chave_sr]
            if n_recs_sr == 0:
                continue

            acertos_acumulados = list(accumulate(self.clicks[chave_sr]))
            self.success[chave_sr] = [
                div_safe(acertos, n_recs_sr) for acertos in acertos_acumulados
            ]

    def resetar(self):
        for chave in self.n_recs:
            self.n_recs[chave] = 0
            self.clicks[chave] = [0] * self.k_max
            self.success[chave] = [-1.0] * self.k_max

    def get_cabecalho(self) -> str:
        return ";".join(f"Success@{k+1}" for k in range(self.k_max))

    def get_resultados(self, chave_sr: int) -> str:
        return ";".join(f"{v:.5f}" if v >= 0 else "" for v in self.success[chave_sr])
