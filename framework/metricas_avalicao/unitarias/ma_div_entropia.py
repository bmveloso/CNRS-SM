#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação Diversidade por Entropia de Shannon."""

from math import log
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


class SED(MAIntermediaria):
    """Classe que define a métrica SED diversidade por entropia de Shannon,
    que avalia a diversidade das recomendações em função da p(x)~=recomendações."""

    def __init__(self, sis_recs: List[SistemaRecomendacao], k_max: int) -> None:
        """Método construtor da métrica SED

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas.
        """

        chaves_srs = list(iterator_chaves(sis_recs))
        self.soma_entropia = {chave: [0.0] * k_max for chave in chaves_srs}
        self.sed = {chave: [-1.0] * k_max for chave in chaves_srs}

        super().__init__(
            "SED: Shannon Entropy Diversity",
            "Diversidade por distribuição de recomendações",
            "Diversidade por Entropia de Shannon das recomendações",
            k_max,
        )

    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        # A FREQUENCIA RELATIVA DAS RECOMENDAÇÕES DOS ITENS É CONTABILIZADA
        # PELO CONTAINER DE ITENS, LOGO NÃO PRECISA SER FEITO AQUI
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
        for chave in self.soma_entropia:
            soma_entr = self.soma_entropia[chave]
            sed = self.sed[chave]
            n_total_recs = ctxto_teste.itens.get_total_recs(chave)
            # Soma acumulada de recomendações por posição
            n_total_recs_acumulado = []
            soma = 0
            for n in n_total_recs:
                soma += n
                n_total_recs_acumulado.append(soma)
            cont = [0] * len(n_total_recs)

            for _, list_freq in ctxto_teste.itens.get_recs(chave):
                for k, n_recs in enumerate(list_freq):
                    if n_recs == 0:
                        continue
                    p = div_safe(n_recs, n_total_recs_acumulado[k])
                    entropia = (-p) * log(p)
                    soma_entr[k] += entropia
                    cont[k] += 1

            for k, n_total in enumerate(cont):
                # normalização pelo valor máximo de entropia
                sed[k] = div_safe(soma_entr[k], log(n_total)) if n_total > 0 else 0.0

    def resetar(self):
        k_max = self.k_max
        for chave in self.soma_entropia:
            self.soma_entropia[chave] = [0.0] * k_max
            self.sed[chave] = [-1.0] * k_max

    def get_cabecalho(self) -> str:
        return ";".join(f"SED@{k+1}" for k in range(self.k_max))

    def get_resultados(self, chave_sr: int) -> str:
        return ";".join(f"{v:.5f}" if v >= 0 else "" for v in self.sed[chave_sr])
