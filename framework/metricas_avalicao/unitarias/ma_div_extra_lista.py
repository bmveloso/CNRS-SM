#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a Métrica de Avaliação Diversidade por Dissimilaridade Extra Lista (ELD)."""

from typing import List, Dict, Set
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_uteis import div_safe
from metricas_avalicao.unitarias.ma_intermediaria import MAIntermediaria
from sistemas_de_recomendacao.sistema_recomendacao import (
    SistemaRecomendacao,
    iterator_chaves,
)


class ELD(MAIntermediaria):
    """Classe que define a métrica Diversidade por Dissimilaridade Extra Lista (ELD)"""

    def __init__(self, sis_recs: List[SistemaRecomendacao], k_max: int) -> None:
        """Método construtor da métrica ELD. Essa implementação não considera os usuários separados.
        A diversidade é calculada considerando a dissimilaridade entre os itens recomendados entre
        duas listas sequênciais do recomendador, para um cálculo computacionalmente eficiente.

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas
        """
        chaves_srs = list(iterator_chaves(sis_recs))
        self.memoria: Dict[int, List[Set[int]]] = {chave: None for chave in chaves_srs}  # type: ignore
        self.soma_div = {chave: [0.0] * k_max for chave in chaves_srs}
        self.num_div = {chave: [0] * k_max for chave in chaves_srs}
        self.eld = {chave: [-1.0] * k_max for chave in chaves_srs}
        # self.max_k_sr = {sr.get_chave(): sr.get_num_recs_avaliar() for sr in sis_recs}
        super().__init__(
            "ELD: Enter-List Diversity",
            "Diversidade entre listas *sequênciais",
            "Diversidade por dissimilaridade entre lista sequênciais",
            k_max,
        )

    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        kmax = self.k_max
        recs_set = set()
        set_recs: List[Set[int]] = []

        # Parte 1: preencher corretamente até len(l_recs)
        for rec in l_recs:
            recs_set.add(rec)
            set_recs.append(set(recs_set))  # <--- CÓPIA segura

        # Parte 2: extender até k_max usando o último set válido
        while len(set_recs) < kmax:
            set_recs.append(set(recs_set))  # copia do último conjunto

        # Se é a primeira vez, apenas armazena a lista
        if self.memoria[chave_sr] is None:
            self.memoria[chave_sr] = set_recs
            return

        # Parte 3: calcular dissimilaridade com memória anterior
        set_recs_ant = self.memoria[chave_sr]
        s_soma_div = self.soma_div[chave_sr]
        s_num_div = self.num_div[chave_sr]

        for k in range(kmax):
            intersecao = len(set_recs[k] & set_recs_ant[k])
            uniao = len(set_recs[k] | set_recs_ant[k])
            s_soma_div[k] += 1.0 - div_safe(intersecao, uniao)
            s_num_div[k] += 1

        # Atualiza memória
        self.memoria[chave_sr] = set_recs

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
            eld = self.eld[chave]
            soma = self.soma_div[chave]
            num = self.num_div[chave]
            for k, (s, n) in enumerate(zip(soma, num)):
                eld[k] = div_safe(s, n) if n > 0 else -1.0

    def resetar(self):
        k_max = self.k_max
        for chave in self.soma_div:
            self.soma_div[chave] = [0.0] * k_max
            self.num_div[chave] = [0] * k_max
            self.eld[chave] = [-1] * k_max
            self.memoria[chave] = None  # type: ignore

    def get_cabecalho(self) -> str:
        return ";".join(f"ELD@{k+1}" for k in range(self.k_max))

    def get_resultados(self, chave_sr: int) -> str:
        return ";".join(f"{v:.5f}" if v >= 0 else "" for v in self.eld[chave_sr])
