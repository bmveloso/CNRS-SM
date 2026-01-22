#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação Hit Rate User."""

from collections import defaultdict
from array import array
from typing import Dict, List, Set
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_uteis import div_safe
from metricas_avalicao.unitarias.ma_intermediaria import MAIntermediaria
from sistemas_de_recomendacao.sistema_recomendacao import (
    SistemaRecomendacao,
    iterator_chaves,
)


class HRu(MAIntermediaria):
    """Classe que define a métrica HRu, que avalia a proporção de usuários
    que receberam pelo menos uma recomendação relevante"""

    def __init__(self, sis_recs: List[SistemaRecomendacao], k_max: int) -> None:
        """Método construtor da métrica HRu - Hit Rate User

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas.
        """

        self.dic_sr_users: Dict[int, List[Set[int]]] = defaultdict(
            self.default_list_set
        )
        self.all_users: Set[int] = set()
        self.hru: Dict[int, array] = defaultdict(self.default_list_menos_um)

        super().__init__(
            "HRu: Hit Rate User",
            "Acurácia de predição usuários",
            "Acertos por usuários distintos",
            k_max,
        )

    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        id_user = acesso.id_usuario
        self.all_users.add(id_user)
        proximo_item = ctxto_u.prox_item_id

        if proximo_item not in l_recs:
            return
        dic_sr_users = self.dic_sr_users[chave_sr]
        kmax = self.k_max

        # Se o item relevante for encontrado, considera acerto em todos os top-k >= k onde o item
        # apareceu, até k_max inclusive, mesmo se l_recs for menor que k_max (caso de cold start).

        for k, rec in enumerate(l_recs):
            if rec == proximo_item:
                for j in range(k, kmax):
                    dic_sr_users[j].add(id_user)
                break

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
        t_u = len(self.all_users)
        kmax = self.k_max
        for chave_sr in iterator_chaves(sis_recs):
            hru = self.hru[chave_sr]
            d_sr_u = self.dic_sr_users[chave_sr]

            # Itera diretamente sem fatiamento extra
            for k, usuarios in zip(range(kmax), d_sr_u):
                hru[k] = div_safe(len(usuarios), t_u)

    def resetar(self):
        self.all_users.clear()
        self.dic_sr_users.clear()
        self.hru.clear()

    def get_cabecalho(self) -> str:
        return ";".join(f"HRu@{k+1}" for k in range(self.k_max))

    def get_resultados(self, chave_sr: int) -> str:
        return ";".join(f"{v:.5f}" if v >= 0 else "" for v in self.hru[chave_sr])
