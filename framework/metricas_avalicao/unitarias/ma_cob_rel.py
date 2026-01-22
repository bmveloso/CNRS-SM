#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação Cobertura de Catálogo Ponderada."""

from typing import List, Set
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_uteis import div_safe
from metricas_avalicao.unitarias.ma_intermediaria import MAIntermediaria
from sistemas_de_recomendacao.sistema_recomendacao import (
    SistemaRecomendacao,
    iterator_chaves,
)


class RC(MAIntermediaria):
    """Classe que define a métrica RC: Relevant Coverage"""

    def __init__(self, sis_recs: List[SistemaRecomendacao], k_max: int) -> None:
        """Método construtor da métrica RC: Relevant Coverage

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas.
        """

        chaves = list(iterator_chaves(sis_recs))
        self.itens_recs = {chave: [set() for _ in range(k_max)] for chave in chaves}
        self.rc = {chave: [-1.0] * k_max for chave in chaves}
        self.itens_lidos: Set[int] = set()
        super().__init__(
            "RC: Relevant Coverage",
            "Cobertura sobre os itens lidos",
            "Cobertura sobre os itens Relevantes",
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
        self.itens_lidos.add(acesso.id_item)

    def final_sessao(
        self,
        sis_recs: List[SistemaRecomendacao],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        self.itens_lidos.add(acesso.id_item)

    def avaliar(
        self, sis_recs: List[SistemaRecomendacao], ctxto_teste: ContextoTeste
    ) -> None:
        rel = self.itens_lidos
        t_itens = float(len(rel))
        itens = self.itens_recs
        rc = self.rc
        kmax = self.k_max
        for sr in rc:
            rc_sr = rc[sr]
            itens_sr = itens[sr]
            for k in range(kmax):
                rc_sr[k] = div_safe(len(itens_sr[k] & rel), t_itens)

    def resetar(self):
        k_max = self.k_max
        self.itens_lidos.clear()
        for chave, itens in self.itens_recs.items():
            self.rc[chave] = [-1.0] * k_max
            for conjunto in itens:
                conjunto.clear()

    def get_cabecalho(self) -> str:
        return ";".join(f"RC@{k+1}" for k in range(self.k_max))

    def get_resultados(self, chave_sr: int) -> str:
        return ";".join(f"{v:.5f}" if v >= 0 else "" for v in self.rc[chave_sr])
