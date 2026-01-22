#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação Número de Listas Completas (NCL)."""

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


class NCL(MAIntermediaria):
    """Classe que define a métrica NCL numero de listas completas, que pode ser usada para avaliar
    a proporção de cold start e outras informações sobre a qualidade das recomendações.
    NCL@k é a proporção de listas de tamanho k que foram completadas.
    O numero de listas incompletas no intante k pode ser calculado como NLI@k = NCL@1 - NCL@k,
    e o número de listas vazias é constante para todo instante k, NLV@k = 1 - NCL@1."""

    def __init__(self, sis_recs: List[SistemaRecomendacao], k_max: int) -> None:
        """Método construtor da métrica NCL

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas.
        """
        chaves = list(iterator_chaves(sis_recs))
        self.num_listas = {chave: [0] * (k_max + 1) for chave in chaves}
        self.ncl = {chave: [0.0] * k_max for chave in chaves}

        super().__init__(
            "NCL: Number of Complete Lists",
            "Cobertura de lista",
            "Número de listas completas, oposto de cold start",
            k_max,
        )

    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        # numero de listas total na primeira posição
        self.num_listas[chave_sr][0] += 1

        if len(l_recs) > self.k_max:
            print(f"l_reca maior que o K_max: {len(l_recs)}, {self.k_max}")

        # Incrementando o número de listas de tamanho k
        for k in range(1, min(len(l_recs), self.k_max) + 1):
            self.num_listas[chave_sr][k] += 1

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
            num_listas = self.num_listas[chave]
            # Calculando a proporção de listas completas
            self.ncl[chave] = [
                div_safe(num_listas[k], num_listas[0]) if num_listas[0] > 0 else -1
                for k in range(1, self.k_max + 1)
            ]

    def resetar(self):
        k_max = self.k_max
        for chave in self.num_listas:
            self.num_listas[chave] = [0] * (k_max + 1)
            self.ncl[chave] = [0.0] * k_max

    def get_cabecalho(self) -> str:
        return ";".join(f"NCL@{k+1}" for k in range(self.k_max))

    def get_resultados(self, chave_sr: int) -> str:
        return ";".join(f"{v:.5f}" if v >= 0 else "" for v in self.ncl[chave_sr])
