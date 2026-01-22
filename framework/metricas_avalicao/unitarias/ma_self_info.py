#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação de Novida de por Self-Information (auto-informação)."""

from math import log
from itertools import accumulate
from typing import Dict, List
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_uteis import div_safe
from metricas_avalicao.unitarias.ma_intermediaria import MAIntermediaria
from sistemas_de_recomendacao.sistema_recomendacao import (
    SistemaRecomendacao,
    iterator_chaves,
)


class SIM(MAIntermediaria):
    """Classe que define a métrica SIM Self-Information Médio,
    que avalia a novidade das recomendações em função da probabilidade do sistema em recomendar os itens.
    Se um evento for muito improvável, ele tem SI alto. Se um evento for muito provável, ele tem SI baixo.
    """

    def __init__(self, sis_recs: List[SistemaRecomendacao], k_max: int) -> None:
        """Método construtor da métrica Self-Information Médio SIM.

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas.
        """
        self.sim: Dict[int, List[float]] = {
            chave: [-1.0] * k_max for chave in iterator_chaves(sis_recs)
        }

        super().__init__(
            "SIM: Self-Information",
            "Novidade por auto-informação",
            "Novidade pela surpresa/informação dos itens recomendados",
            k_max,
        )

    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        # A FREQUENCIA RELATIVA DAS RECOMENDAÇÕES DOS ITENS É CONTABILIZADA PELO CONTAINER DE ITENS,
        # LOGO NÃO PRECISA SER FEITO AQUI
        return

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
        for chave in iterator_chaves(sis_recs):
            k_max = sis_recs[chave].get_num_recs_avaliar()
            if k_max == 0:
                continue
            # Soma acumulada de recomendações por posição
            n_total_recs = list(accumulate(ctxto_teste.itens.get_total_recs(chave)))
            normas = [log(n, 2) if n > 0 else 0 for n in n_total_recs]
            cont = [0] * k_max
            acc_si = [0.0] * k_max

            for _, list_freq in ctxto_teste.itens.get_recs(chave):
                for k, n_recs in enumerate(list_freq):
                    if n_recs == 0:
                        continue
                    cont[k] += 1
                    p = div_safe(n_recs, n_total_recs[k])
                    acc_si[k] += (-log(p, 2)) / normas[k]  # SI(x)/SI(max)
            # Média
            sim_chave = self.sim[chave]
            for k in range(k_max):
                sim_chave[k] = div_safe(acc_si[k], cont[k]) if cont[k] > 0 else -1.0

    def resetar(self):
        k_max = self.k_max
        for chave in self.sim:
            self.sim[chave] = [-1] * k_max

    def get_cabecalho(self) -> str:
        return ";".join(f"SIM@{k+1}" for k in range(self.k_max))

    def get_resultados(self, chave_sr: int) -> str:
        return ";".join(f"{v:.5f}" if v >= 0 else "" for v in self.sim[chave_sr])
