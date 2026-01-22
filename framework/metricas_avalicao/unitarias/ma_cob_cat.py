#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação Cobertura de Catálogo."""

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


class CC(MAIntermediaria):
    """Classe que define a métrica CC - Cobertuira de Catálogo"""

    def __init__(self, sis_recs: List[SistemaRecomendacao], k_max: int) -> None:
        """Método construtor da métrica Cobertura de Catálogo

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas.
        """
        chaves = list(iterator_chaves(sis_recs))
        self.itens_recs = {chave: [set() for _ in range(k_max)] for chave in chaves}
        self.cob_cat = {chave: [-1.0] * k_max for chave in chaves}

        super().__init__(
            "CC: Catalog Coverage",
            "Cobertura de catálogo",
            "Cobertura sobre todos os itens disponíveis",
            k_max,
        )

    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        itens_recs = self.itens_recs[chave_sr]
        for k in range(self.k_max):
            itens_recs[k].update(l_recs[: k + 1])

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
        t_itens = float(ctxto_teste.itens.get_num_itens())
        itens = self.itens_recs
        cc = self.cob_cat
        kmax = self.k_max
        for sr in self.cob_cat:
            cc_sr = cc[sr]
            itens_sr = itens[sr]
            for k in range(kmax):
                cc_sr[k] = div_safe(len(itens_sr[k]), t_itens)

    def resetar(self):
        k_max = self.k_max
        for chave, itens in self.itens_recs.items():
            self.cob_cat[chave] = [-1] * k_max
            for conjunto in itens:
                conjunto.clear()

    def get_cabecalho(self) -> str:
        return ";".join(f"CC@{k+1}" for k in range(self.k_max))

    def get_resultados(self, chave_sr: int) -> str:
        return ";".join(f"{v:.5f}" if v >= 0 else "" for v in self.cob_cat[chave_sr])
