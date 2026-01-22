#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação Personalized."""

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


class Personalized(MAIntermediaria):
    """Classe que define a métrica Personalized, que avalia a personalização das
    lista de um sistema de recomendação por usuários.
    Na versão atual, não havalia todos os pares de usuários, mas somente uma amostragem
    de usuários.
    """

    def __init__(self, sis_recs: List[SistemaRecomendacao], k_max: int) -> None:
        """Método construtor da métrica Personalized - Personalização por usuário.

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas.
        """
        # lista de recs por sistema de recomendação e usuário
        self.recs_sr_u: Dict[int, Dict[int, List[Set[int]]]] = {}
        self.similaridade: Dict[int, List[float]] = {}
        self.person: Dict[int, List[float]] = {}
        for chave in iterator_chaves(sis_recs):
            self.similaridade[chave] = [0.0 for _ in range(k_max)]
            self.person[chave] = [-1 for _ in range(k_max)]

        super().__init__(
            "PersU: Personalized",
            "Personalização por usuários",
            "Listas distintas para usuários distintos",
            k_max,
        )

    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        if not l_recs:
            return

        user_id = acesso.id_usuario

        if chave_sr not in self.recs_sr_u:
            self.recs_sr_u[chave_sr] = {user_id: [set() for _ in range(self.k_max)]}
        if user_id not in self.recs_sr_u[chave_sr]:
            self.recs_sr_u[chave_sr][user_id] = [set() for _ in range(self.k_max)]
        recs_sr_u = self.recs_sr_u[chave_sr][user_id]

        for k, rec in enumerate(l_recs):
            recs_sr_u[k].add(rec)

    def final_sessao(
        self,
        sis_recs: List[SistemaRecomendacao],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        return

    def avaliar_fatorial(self, chave_sr: int, kmax: int) -> None:
        recs_sr_u = self.recs_sr_u[chave_sr]
        user_ids = list(recs_sr_u.keys())
        n_pares = div_safe(len(user_ids) * (len(user_ids) - 1), 2)

        sim = self.similaridade[chave_sr]

        for i, user_id_1 in enumerate(user_ids[:-1]):
            for user_id_2 in user_ids[i + 1 :]:
                recs_1 = set()
                recs_2 = set()

                for k in range(kmax):
                    recs_1.update(recs_sr_u[user_id_1][k])
                    recs_2.update(recs_sr_u[user_id_2][k])
                    intercessao = len(recs_1.intersection(recs_2))
                    uniao = len(recs_1.union(recs_2))
                    sim[k] += div_safe(intercessao, uniao)
        person = self.person[chave_sr]
        for k in range(kmax):
            person[k] = 1.0 - (sim[k] / n_pares)

    def avaliar_amostragem(self, chave_sr: int, kmax: int) -> None:
        if chave_sr not in self.recs_sr_u:
            return
        recs_sr_u = self.recs_sr_u[chave_sr]
        user_ids = list(recs_sr_u.keys())

        # Remove usuários com menos de 2 recomendações, quando há mais de 1K usuários
        if len(user_ids) > 1_000:
            user_ids = [u for u in user_ids if len(recs_sr_u[u][0]) > 1]

        n_pares = 0
        sim = self.similaridade[chave_sr]

        for i, user_id_1 in enumerate(user_ids[:-1]):
            for user_id_2 in user_ids[i + 1 : i + 4]:  # 3 próximos
                recs_1 = set()
                recs_2 = set()

                for k in range(kmax):
                    recs_1.update(recs_sr_u[user_id_1][k])
                    recs_2.update(recs_sr_u[user_id_2][k])
                    intercessao = len(recs_1.intersection(recs_2))
                    uniao = len(recs_1.union(recs_2))
                    sim[k] += div_safe(intercessao, uniao)
                    n_pares += 1
        if n_pares == 0:
            return
        person = self.person[chave_sr]
        for k in range(kmax):
            person[k] = 1.0 - (sim[k] / n_pares)

    def avaliar(
        self, sis_recs: List[SistemaRecomendacao], ctxto_teste: ContextoTeste
    ) -> None:
        for chave_sr in iterator_chaves(sis_recs):
            # self.avaliar_fatorial(chave_sr, sis_recs[chave_sr].get_num_recs_avaliar())
            self.avaliar_amostragem(chave_sr, sis_recs[chave_sr].get_num_recs_avaliar())

    def resetar(self):
        for chave in self.person:
            self.similaridade[chave] = [0.0 for _ in range(self.k_max)]
            self.person[chave] = [-1 for _ in range(self.k_max)]

    def get_cabecalho(self) -> str:
        return ";".join(f"PersU@{k+1}" for k in range(self.k_max))

    def get_resultados(self, chave_sr: int) -> str:
        return ";".join(f"{v:.5f}" if v >= 0 else "" for v in self.person[chave_sr])
