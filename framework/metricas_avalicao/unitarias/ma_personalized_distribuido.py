#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação Personalized."""

from array import array
from collections import defaultdict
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
        self.k_max = k_max
        self.similaridade: Dict[int, array] = defaultdict(self.default_list_float_zeros)
        self.n_pares: Dict[int, int] = defaultdict(int)
        self.person: Dict[int, array] = defaultdict(self.default_list_menos_um)
        self.recs_sr_u: Dict[int, Dict[int, List[Set[int]]]] = defaultdict(
            self.default_dict_list_set
        )
        self._usuarios_finalizados = []
        self.max_k_sr = {sr.get_chave(): sr.get_num_recs_avaliar() for sr in sis_recs}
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
        recs_sr_u = self.recs_sr_u[chave_sr][user_id]
        if user_id == 541528:
            print(f"l_recs={l_recs} para 541528")
        for k, rec in enumerate(l_recs):
            recs_sr_u[k].add(rec)

    def comparar_usuario(
        self, sis_recs: List[SistemaRecomendacao], user_id: int
    ) -> None:
        usuarios_finalizados = self._usuarios_finalizados

        for chave_sr in iterator_chaves(sis_recs):
            recs_sr_u = self.recs_sr_u[chave_sr]
            sim = self.similaridade[chave_sr]
            n_pares = 0
            k_max = self.max_k_sr[chave_sr]
            if k_max == 0:
                continue

            # Comparar com os últimos 3 usuários finalizados
            for user_id_2 in usuarios_finalizados:
                recs_1 = set(recs_sr_u[user_id][0])  # Inicializa com k=0
                recs_2 = set(recs_sr_u[user_id_2][0])  # Inicializa com k=0
                intercessao = len(recs_1 & recs_2)
                uniao = len(recs_1 | recs_2)
                sim[0] += div_safe(intercessao, uniao)
                n_pares += 1

                for k in range(1, k_max):
                    recs_1.update(recs_sr_u[user_id][k])
                    recs_2.update(recs_sr_u[user_id_2][k])
                    intercessao = len(recs_1 & recs_2)
                    uniao = len(recs_1 | recs_2)
                    sim[k] += div_safe(intercessao, uniao)

            # Salvando numero de pares
            self.n_pares[chave_sr] += n_pares

        # Atualizar a lista de usuários finalizados
        usuarios_finalizados.append(user_id)
        # vamos comparar cada usuário com outros (5*2) 10 usuários,
        # sendo assim mantemos memória de 5 usuários
        if len(usuarios_finalizados) > 5:
            user_removido = usuarios_finalizados.pop(0)
            for chave_sr in iterator_chaves(sis_recs):
                if user_removido in self.recs_sr_u[chave_sr]:
                    del self.recs_sr_u[chave_sr][user_removido]  # Remover da memória

    def final_sessao(
        self,
        sis_recs: List[SistemaRecomendacao],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        # Verifica se é a última sessão do usuário
        if ctxto_u.n_sessao != ctxto_u.qtd_sessoes:
            return

        id_usuario = acesso.id_usuario
        if id_usuario in self.recs_sr_u[0]:
            self.comparar_usuario(sis_recs, id_usuario)

    def avaliar(
        self, sis_recs: List[SistemaRecomendacao], ctxto_teste: ContextoTeste
    ) -> None:
        usuarios_restantes = set(self.recs_sr_u[0].keys()) - set(
            self._usuarios_finalizados
        )
        for u in usuarios_restantes:
            self.comparar_usuario(sis_recs, u)

        for chave_sr in iterator_chaves(sis_recs):
            n_pares = self.n_pares[chave_sr]
            if n_pares > 0:
                k_max = self.max_k_sr[chave_sr]
                person = self.person[chave_sr]
                sim = self.similaridade[chave_sr]
                for k in range(k_max):
                    person[k] = 1.0 - (sim[k] / n_pares)

    def resetar(self):
        self.similaridade.clear()
        self.person.clear()
        self.n_pares.clear()
        self.recs_sr_u.clear()
        self._usuarios_finalizados.clear()

    def get_cabecalho(self) -> str:
        return ";".join(f"PersU@{k+1}" for k in range(self.k_max))

    def get_resultados(self, chave_sr: int) -> str:
        return ";".join(f"{v:.5f}" if v >= 0 else "" for v in self.person[chave_sr])
