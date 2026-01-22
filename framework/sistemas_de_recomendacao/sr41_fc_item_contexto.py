#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe de Filtragem Colaborativa baseado em Itens e Contexto."""

import sys
from typing import Dict, List, Tuple
from bidict import bidict
import numpy as np
from scipy.sparse import coo_matrix
from sklearn.neighbors import NearestNeighbors
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA, SEGUNDOS_UM_DIA, recencia_to_str
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class SRFCItemContexto(SistemaRecomendacao):
    """Classe que implementa um Sistema de Recomendação de Filtragem Colaborativa baseado
        em Itens mais informações Contextuais de recomendação"""

    def __init__(
        self,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
        lim_rec: int = SEGUNDOS_UM_DIA,
    ):
        """Esta classe define o sistema de recomendação de filtragem colaborativa baseado no 
        contexo dos itens

        Args:
            n_recs (int, optional): nome do sistema. 
                Defaults to N_REC_JOA.
            n_tops (int, optional): numero de itens para recomendar. 
                Defaults to N_REC_JOA.
            rec_alvo (bool, optional): numero de itens para manter na memória. 
                Defaults to False.
            lim_rec (int, optional): limiar de recencia. 
                Defaults to SEGUNDOS_UM_DIA.
        """

        self.hash_itens: bidict = bidict()
        self.hash_users: Dict[int, int] = {}
        self.memoria_acessos: Dict[int, Dict[int, Tuple[int, int]]] = {}
        self.knn = None
        self.top_itens_similares_por_item = None

        self.n_users: int = 0
        self.n_itens: int = 0

        self.max_itens_ajustado: int = 0
        self.max_users_ajustado: int = 0

        self.lim_rec = lim_rec
        p_e = self.parametros_especificos()
        aleatorio = n_tops > n_recs
        nome = "Filtragem Colaborativa;Memória;Baseado em Itens;+ Contexto"
        alias = (
            f"41-FCI+Ctxto_NR{n_recs}_NT{n_tops}"
            f"{'_A' if n_tops > n_recs else ''}{'_RA' if rec_alvo else ''}"
            f"_LR{recencia_to_str(lim_rec)}"
        )
        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e)

    def parametros_especificos(self) -> str:
        """Este método retorna os parâmetros específicos do sistema de recomendação"""
        return (
            f"lim_rec:{self.lim_rec}, "
            f"M[IxU]: {self.max_itens_ajustado}x{self.max_users_ajustado}"
        )

    def acumular(
        self, acesso: Acesso, ctxto_u: ContextoUsuario, rating: int = 1
    ) -> None:
        s_mem_acessos = self.memoria_acessos
        item_alvo = acesso.id_item
        usuario_alvo = acesso.id_usuario
        tempo_corrente = acesso.ts_corrente

        if usuario_alvo not in self.hash_users:
            self.hash_users[usuario_alvo] = self.n_users
            self.n_users += 1
        # os usuários são indexados com outros ids para melhorar a performance
        id_usuario = self.hash_users[usuario_alvo]

        if item_alvo not in self.hash_itens:
            self.hash_itens[item_alvo] = self.n_itens
            self.n_itens += 1
        # os itens são indexados com outros ids para melhorar a performance
        id_item = self.hash_itens[item_alvo]

        if id_item not in s_mem_acessos:
            s_mem_acessos[id_item] = {}

        if id_usuario in s_mem_acessos[id_item]:
            # somente atualiza se for para dar um rating positivo
            if rating == 1:
                s_mem_acessos[id_item][id_usuario] = (rating, tempo_corrente)
            return
        # item novo, pode receber valor de rating positivo ou negativo
        s_mem_acessos[id_item][id_usuario] = (rating, tempo_corrente)

    def mapear_pares(
        self, ts_min: int
    ) -> Tuple[Tuple[int], Tuple[Tuple[int], Tuple[int]]]:
        """Este método mapeia os pares de itens e usuários que acessaram

        Args:
            ts_min (int): timestamp mínimo para considerar o acesso

        Returns:
            Tuple[Tuple[int], Tuple[Tuple[int], Tuple[int]]]: ratings para pares de itens e
                usuários
        """
        res = [
            (item, usuario, tempo, rating)
            for item, dic_users in self.memoria_acessos.items()
            for usuario, (rating, tempo) in dic_users.items()
            if tempo > ts_min  # adiciona somente os casos acima do TS_min
        ]
        itens, usuarios, _, ratings = zip(*res)  # inverso da função zip
        # Verificar se vamos usar ou não a variável tempo, caso negativo liberar memória
        return (ratings, (itens, usuarios))

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        max_itens = self.n_itens
        max_users = self.n_users

        matriz_esparsa_itens_usuarios = coo_matrix(
            self.mapear_pares(tempo_corrente - self.lim_rec),
            shape=(max_itens, max_users),
            dtype=np.int8,
        )
        # matriz_esparsa_itens_usuarios = matriz_esparsa_itens_usuarios.sign()
        # #aplicando operacao de sinal para remover acessos duplicados que se somam

        knn = NearestNeighbors(
            metric="cosine",
            algorithm="brute",
            # ATENÇÃO que o próprio item é vizinho de si e sempre é retornado
            n_neighbors=self.n_tops,
            n_jobs=1,  # 1 para fixar em um único processamento foi muito mais eficiente
        )
        knn.fit(matriz_esparsa_itens_usuarios)
        indices = knn.kneighbors(
            matriz_esparsa_itens_usuarios, return_distance=False)

        self.max_itens_ajustado = max_itens
        self.max_users_ajustado = max_users
        self.p_especs = self.parametros_especificos()
        self.knn = knn
        self.top_itens_similares_por_item = indices

    def get_vetor_item(self, item_alvo: int):
        """Este método retorna um vetor de ratings de um item alvo

        Args:
            item_alvo (int): id do item alvo

        Returns:
            matrix: vetor de ratings do item alvo
        """
        s_n_max_users_ajustado = self.max_users_ajustado
        usuarios = self.memoria_acessos[item_alvo].keys()
        ratings = [self.memoria_acessos[item_alvo][u][0] for u in usuarios]
        shape = (1, s_n_max_users_ajustado)
        vetor_item = np.zeros(shape, dtype=np.int8)
        for usuario, rating in zip(usuarios, ratings):
            if usuario >= s_n_max_users_ajustado:
                continue
            vetor_item[0, usuario] = rating
        return vetor_item

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        s_hash_itens = self.hash_itens
        item_alvo = acesso.id_item

        if item_alvo not in s_hash_itens:
            return []

        top_itens = []
        novo_id_item = s_hash_itens[item_alvo]
        if novo_id_item < self.max_itens_ajustado:  # caso = "ajustado"
            if self.top_itens_similares_por_item is None:
                print("Erro top_itens_similares_por_item é None")
                sys.exit()
            top_itens = list(self.top_itens_similares_por_item[novo_id_item])
        else:  # caso = "item novo, não ajustado"
            v_item = self.get_vetor_item(s_hash_itens[item_alvo])
            s_knn = self.knn
            if s_knn is not None:
                top_itens = list(s_knn.kneighbors(
                    v_item, return_distance=False)[0])

        top_itens = [s_hash_itens.inverse[i] for i in top_itens]

        s_n_recs = self.n_recs
        if self.aleatorio and len(top_itens) > s_n_recs:
            l_recs = self.escolha_aleatoria(top_itens, top_itens.index)
        else:
            l_recs = top_itens[:s_n_recs]
        l_recs = self.pos_proces_l_rec(item_alvo, l_recs)

        # acumular o -1 somente se não houver click em nenhum deles
        proximo_item = ctxto_u.prox_item_id
        if proximo_item not in l_recs:
            # uma possibilidade é atribuir -1 somente ao 1º item, o mais provável de ser clicado.
            acesso_rec = Acesso(acesso.ts_corrente, acesso.id_usuario, l_recs[0], acesso.categoria_item)
            self.acumular(acesso_rec, ctxto_u, -1)
            # TESTEI e o CTR ficou similar ao do modelo sem contexto.

            # anteriormente eu estava atribuindo -1 a todos os itens
            # CTR era pior que o do modelo sem contexto
            # for pos, item_rec in enumerate(l_recs):
            #    acesso_rec = Acesso(acesso.ts_corrente, acesso.id_usuario, item_rec, acesso.categoria_item)
            #    self.acumular(acesso_rec, ctxto_u, -1)

            # TESTEI adicionar pesos negativos aos itens segundo a ordem do mais provável ao menos,
            # atribuindo inteiro ao invés de fracional, mas o resultado foi pior ainda, descartei.
            # self.acumular(acesso_rec, ctxto_u, pos-4)

            #como Acesso é singleton, preciso recriar o acesso como o valor correto de item_id
            acesso = Acesso(acesso.ts_corrente, acesso.id_usuario, item_alvo, acesso.categoria_item)

        return l_recs
