#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe Filtragem Colaborativa baseado em Itens que opera de forma simples"""

from typing import Dict, Generator, List, Tuple
from bidict import bidict
import numpy as np
from scipy.sparse import coo_matrix
from sklearn.neighbors import NearestNeighbors
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA, SEGUNDOS_UM_DIA, recencia_to_str
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class SRFCItemAjustavelSimples(SistemaRecomendacao):
    """
    Classe que implementa um sistema de recomendação de filtragem colaborativa baseado em itens.
    Nessa versão a matriz de Itens x Usuários é ajustavel, pelo parâmetro min_leituras, ou seja,
    somente os itens que tiverem um número mínimo de leituras (de usuários diferentes) entrará na
    matriz. Dessa forma, quanto maior o limiar, mais justa será a matriz e potencialmente menos
    esparsa. Essa implementação utiliza de dicionário bidict que é ótimo para a identificação da
    chave dado valor em O(1). Como a criação da matriz, é feita a partir de um filtro de mínimo de
    leituras, a ordem dos itens e usuários não é garantida, o que modifica a matriz e gera
    resultados diferentes da versão que não é ajustável.
    """

    def __init__(
        self,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
        lim_rec: int = SEGUNDOS_UM_DIA,
        min_leituras: int = 1,
    ):
        """Esta classe define o sistema de recomendação de filtragem colaborativa baseado em itens

        Args:
            n_recs (int, optional): nome do sistema.
                Defaults to N_REC_JOA.
            n_tops (int, optional): numero de itens para recomendar.
                Defaults to N_REC_JOA.
            rec_alvo (bool, optional): numero de itens para manter na memória.
                Defaults to False.
            lim_rec (int, optional): limiar de recencia dos itens.
                Defaults to SEGUNDOS_UM_DIA.
            min_leituras (int, optional): Número mínimo de leituras do item para entrar na matriz.
                Defaults to 1.
        """
        self.hash_itens: bidict[int, int] = bidict()
        self.hash_users: Dict[int, int] = {}
        self.memoria_acessos: Dict[int, Dict[int, int]] = {}
        self.knn = None
        self.vizinhos_indices = None  # top_itens_similares_por_item

        self.max_itens_ajustado: int = 0
        self.max_users_ajustado: int = 0

        self.lim_rec = lim_rec
        self.min_leituras = min_leituras
        p_e = self.parametros_especificos()
        aleatorio = n_tops > n_recs
        nome = "Filtragem Colaborativa;Memória;Baseado em Itens;Matriz Ajustável"
        alias = (
            f"44-FCI_NR{n_recs}_NT{n_tops}"
            f"{'_A' if n_tops > n_recs else ''}{'_RA' if rec_alvo else ''}"
            f"_LR{recencia_to_str(lim_rec)}_mL{min_leituras}"
        )
        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e)

    def parametros_especificos(self) -> str:
        """Este método retorna os parâmetros específicos do sistema de recomendação"""
        return (
            f"lim_rec:{self.lim_rec}, "
            f"min_leituras:{self.min_leituras}, "
            f"M[IxU]: {self.max_itens_ajustado}x{self.max_users_ajustado}"
        )

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        s_memoria_acessos = self.memoria_acessos
        item_alvo = acesso.id_item
        usuario_alvo = acesso.id_usuario
        tempo_corrente = acesso.ts_corrente

        if item_alvo not in s_memoria_acessos:
            s_memoria_acessos[item_alvo] = {}
        s_memoria_acessos[item_alvo][usuario_alvo] = tempo_corrente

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

        def filtrar_min_leituras(ts_min: int) -> Dict[int, List[int]]:
            acessos_validos: Dict[int, List[int]] = {}
            for item_id, dic_users in self.memoria_acessos.items():
                aux = []
                for usuario, tempo in dic_users.items():
                    if tempo < ts_min:
                        continue
                    aux.append(usuario)
                if len(aux) >= self.min_leituras:
                    acessos_validos[item_id] = aux
            return acessos_validos

        def codificar_ids(
            acessos_validos: Dict[int, List[int]],
        ) -> Dict[int, List[int]]:
            acessos_codificado: Dict[int, List[int]] = {}
            hash_itens: bidict = bidict()
            hash_users: Dict[int, int] = {}
            cont_itens = 0
            cont_users = 0
            for item_id, list_users in acessos_validos.items():
                hash_itens[item_id] = cont_itens
                cont_itens += 1
                item_id_cod = hash_itens[item_id]
                acessos_codificado[item_id_cod] = []
                for usuario_id in list_users:
                    if usuario_id not in hash_users:
                        hash_users[usuario_id] = cont_users
                        cont_users += 1
                    usuario_id_cod = hash_users[usuario_id]
                    acessos_codificado[item_id_cod].append(usuario_id_cod)
            self.hash_itens = hash_itens
            self.hash_users = hash_users
            self.max_itens_ajustado = cont_itens
            self.max_users_ajustado = cont_users
            return acessos_codificado

        tentativas = 0
        max_tentativas = 24  # dado menor valor de lim_tempo é 1 hora -> 24hs para tsmin
        acessos_validos = {}

        # self.n_tops é o número de itens minimos para o knn funcionar, n_samples >= n_vizinhos
        while len(acessos_validos) < self.n_tops and tentativas < max_tentativas:
            acessos_validos = filtrar_min_leituras(ts_min)
            tentativas += 1
            ts_min -= self.lim_rec
        # if len(acessos_validos) < self.n_tops:
        #   raise ValueError("Não encontramos acessos válidos dentro do limite de tentativas.")

        acessos_codificado = codificar_ids(acessos_validos)

        res = [
            (item, usuario, 1)
            for item, list_users in acessos_codificado.items()
            for usuario in list_users
        ]
        itens, usuarios, ratings = zip(*res)
        return (ratings, (itens, usuarios))

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        tuplas = self.mapear_pares(tempo_corrente - self.lim_rec)
        matriz_esparsa_i_u = coo_matrix(
            tuplas,
            shape=(self.max_itens_ajustado, self.max_users_ajustado),
            dtype=np.int8,
        )

        n_vizinhos = min(self.max_itens_ajustado - 1, self.n_tops)

        knn = NearestNeighbors(
            metric="cosine",
            algorithm="brute",
            n_neighbors=n_vizinhos,
            n_jobs=1,
        )
        knn.fit(matriz_esparsa_i_u)
        indices = knn.kneighbors(matriz_esparsa_i_u, return_distance=False)

        self.knn = knn
        self.vizinhos_indices = indices
        self.p_especs = self.parametros_especificos()

    def get_vetor_item(self, item_alvo: int):
        """Este método retorna um vetor de ratings de um item alvo

        Args:
            item_alvo (int): id do item alvo

        Returns:
            matrix: vetor de ratings do item alvo
        """
        s_n_max_users_ajustado = self.max_users_ajustado
        usuarios = self.memoria_acessos[item_alvo].keys()
        shape = (1, s_n_max_users_ajustado)
        vetor_item = np.zeros(shape, dtype=np.int8)
        hash_users = self.hash_users
        for usuario in usuarios:
            id_usuario = hash_users.get(usuario, s_n_max_users_ajustado)
            if id_usuario >= s_n_max_users_ajustado:
                continue
            vetor_item[0, id_usuario] = 1
        return vetor_item

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        s_hash_itens = self.hash_itens
        item_alvo = acesso.id_item
        
        # caso = "item não ajustado"
        if item_alvo not in s_hash_itens:
            return []

        # caso = "item ajustado"
        novo_id_item = s_hash_itens[item_alvo]
        if self.vizinhos_indices is None:
            raise ValueError("Erro vizinhos_indices é None")
        top_itens = list(self.vizinhos_indices[novo_id_item])

        s_n_recs = self.n_recs
        if self.aleatorio and len(top_itens) > s_n_recs:
            l_recs = self.escolha_aleatoria(top_itens, top_itens.index)
        else:
            l_recs = top_itens[:s_n_recs]

        # revertendo os ids codificados
        l_recs = [s_hash_itens.inverse[i] for i in l_recs]

        return self.pos_proces_l_rec(item_alvo, l_recs)

    def start_recs(
        self, acesso: Acesso, ctxto_u: ContextoUsuario
    ) -> Generator[int, None, None]:
        s_hash_itens = self.hash_itens
        item_alvo = acesso.id_item

        # caso item não ajustado
        if item_alvo not in s_hash_itens:
            return

        novo_id_item = s_hash_itens[item_alvo]
        if self.vizinhos_indices is None:
            raise ValueError("Erro vizinhos_indices é None")

        # Gerador, inverter a medida que é necessário
        for rec in list(self.vizinhos_indices[novo_id_item]):
            yield s_hash_itens.inverse[rec]  # pylint: disable=unsubscriptable-object
