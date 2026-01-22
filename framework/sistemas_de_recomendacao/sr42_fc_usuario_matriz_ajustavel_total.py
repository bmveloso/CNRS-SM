#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe de Filtragem Colaborativa baseado em Usuários."""

from typing import Dict, Generator, List, Tuple
from heapq import nlargest
from bidict import bidict
import numpy as np
from scipy.sparse import coo_matrix
from sklearn.neighbors import NearestNeighbors
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA, SEGUNDOS_UM_DIA, recencia_to_str
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class SRFCUsuarioAjustavelTotal(SistemaRecomendacao):
    """Classe Sistema de Recomendação de Filtragem Colaborativa baseado em Memória de Usuários.

    Nessa versão a matriz de Usuários x Itens é ajustavel, pelo parâmetro min_leituras e lim_rec,
    ou seja, somente os usuários que tiverem um número mínimo de leituras (de itens diferentes)
    dentro uma janela de tempo (ts atual x lim_rec) entrará na matriz. Dessa forma, quanto maior os
    limiares, mais justa será a matriz. O valor da distância (inverso da similaridade) é utilizado
    como peso para cada item. Essa implementação também utiliza de dicionário bidict que é ótimo
    para a identificação da chave dado valor em O(1)."""

    def __init__(
        self,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
        lim_rec: int = SEGUNDOS_UM_DIA,
        n_vizinhos: int = 100,
        min_leituras: int = 1,
        max_leituras: int = 1000,
        modo: int = 2,
    ):
        """Esta classe define o sistema de recomendação de filtragem colaborativa baseado em
        usuários

        Args:
            n_recs (int, optional): nome do sistema.
                Defaults to N_REC_JOA.
            n_tops (int, optional): numero de itens para recomendar.
                Defaults to N_REC_JOA.
            rec_alvo (bool, optional): numero de itens para manter na memória.
                Defaults to False.
            lim_rec (int, optional): limiar de recencia.
                Defaults to SEGUNDOS_UM_DIA.
            min_leituras (int, optional): Número mínimo de leituras do item para entrar na matriz.
                Defaults to 1.
            max_leituras (int, optional): Número máximo de leituras do item para entrar na matriz.
                Defaults to 1000.
            modo (int, optional): Modo de cálculo dos pesos.
                1 - First (Primeiros itens dos vizinhos mais similares),
                2 - Sum (top itens da soma proporcional a distancia dos vizinhos),
                3 - Mean (top itens proporcional a média da distância dos vizinhos).
                Defaults to 2.
                Em testes, o modo 2 apresentou melhores resultados, seguido pelo modo 1.
        """
        self.hash_itens: Dict[int, int] = {}
        self.hash_users: bidict[int, int] = bidict()
        self.memoria_acessos: Dict[int, Dict[int, int]] = {}

        self.lim_tempo = lim_rec
        self.n_vizinhos = n_vizinhos
        self.min_leituras = min_leituras
        self.max_leituras = max_leituras

        self.max_itens_ajustado: int = 0
        self.max_users_ajustado: int = 0
        self.knn = None
        self.top_usuarios_sim_por_u = None
        self.distancias_top_usuarios_sim_por_u = None
        self.modo = modo
        p_e = self.parametros_especificos()
        aleatorio = n_tops > n_recs
        nome = "Filtragem Colaborativa;Memória;Baseado em Usuários;Matriz Ajustável"
        alias = (
            f"42-FCU_NR{n_recs}_NT{n_tops}"
            f"{'_A' if n_tops > n_recs else ''}{'_RA' if rec_alvo else ''}"
            f"_LR{recencia_to_str(lim_rec)}_NV{n_vizinhos}"
            f"_mL{min_leituras}_ML{max_leituras}_M{modo}"
        )
        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e)

    def parametros_especificos(self) -> str:
        """Este método retorna os parâmetros específicos do sistema de recomendação."""
        return (
            f"lim_tempo:{self.lim_tempo}, "
            f"min_leituras:{self.min_leituras}, "
            f"max_leituras:{self.max_leituras}, "
            f"M[UxI]: {self.max_users_ajustado}x{self.max_itens_ajustado}, "
            f"n_vizinhos:{self.n_vizinhos}, "
            f"modo:{self.modo} {'First' if self.modo == 1 else 'Sum' if self.modo == 2 else 'Mean'}, "
            f"folds:{ContextoTeste.get_instance().fold_atual}, "
        )

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        if acesso.id_usuario not in self.memoria_acessos:
            self.memoria_acessos[acesso.id_usuario] = {}
        self.memoria_acessos[acesso.id_usuario][acesso.id_item] = acesso.ts_corrente

    def mapear_pares(
        self, ts_min: int
    ) -> Tuple[Tuple[int], Tuple[Tuple[int], Tuple[int]]]:
        """Este método mapeia os pares de itens e usuários que acessaram

        Args:
            ts_min (int): timestamp mínimo para considerar o acesso

        Returns:
            Tuple[Tuple[int], Tuple[Tuple[int], Tuple[int]]]: ratings por pares de usuários e itens.
        """

        def filtrar_leituras(ts_min: int) -> Dict[int, List[int]]:
            acessos_validos: Dict[int, List[int]] = {}
            min_leituras = self.min_leituras
            max_leituras = self.max_leituras
            for user_id, dic_itens in self.memoria_acessos.items():
                valid_items = [
                    item for item, tempo in dic_itens.items() if tempo >= ts_min
                ]
                if min_leituras <= len(valid_items) <= max_leituras:
                    acessos_validos[user_id] = valid_items
            return acessos_validos

        def codificar_ids(
            acessos_validos: Dict[int, List[int]],
        ) -> Dict[int, List[int]]:
            acessos_codificados: Dict[int, List[int]] = {}
            hash_itens: Dict[int, int] = {}
            hash_users: bidict[int, int] = bidict()
            cont_itens, cont_users = 0, 0
            for user_id, list_itens in acessos_validos.items():
                hash_users[user_id] = cont_users
                acessos_codificados[cont_users] = []
                for item_id in list_itens:
                    if item_id not in hash_itens:
                        hash_itens[item_id] = cont_itens
                        cont_itens += 1
                    acessos_codificados[cont_users].append(hash_itens[item_id])
                cont_users += 1
            self.hash_itens = hash_itens
            self.hash_users = hash_users
            self.max_itens_ajustado = cont_itens
            self.max_users_ajustado = cont_users
            return acessos_codificados

        tentativas = 0
        max_tentativas = 24  # dado menor valor de lim_tempo é 1 hora -> 24hs para tsmin
        acessos_validos = {}

        # self.n_tops é o número de itens minimos para o knn funcionar, n_samples >= n_vizinhos
        while len(acessos_validos) == 0 and tentativas < max_tentativas:
            acessos_validos = filtrar_leituras(ts_min)
            tentativas += 1
            ts_min -= self.lim_tempo
        # if len(acessos_validos) == 0:
        #    raise ValueError("Não foi possível encontrar acessos válidos dentro do limite de tentativas.")

        acessos_codificados = codificar_ids(acessos_validos)

        res = [
            (item, usuario, 1)
            for usuario, list_itens in acessos_codificados.items()
            for item in list_itens
        ]
        itens, usuarios, ratings = zip(*res)
        return (ratings, (usuarios, itens))

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        tuplas = self.mapear_pares(tempo_corrente - self.lim_tempo)

        matriz_esparsa_u_i = coo_matrix(
            tuplas,
            shape=(self.max_users_ajustado, self.max_itens_ajustado),
            dtype=np.int8,
        )

        n_vizinhos = min(self.max_users_ajustado - 1, self.n_vizinhos)

        knn = NearestNeighbors(
            metric="cosine",
            algorithm="brute",
            n_neighbors=n_vizinhos,
            n_jobs=1,
        )
        knn.fit(matriz_esparsa_u_i)
        distancias, indices = knn.kneighbors(matriz_esparsa_u_i)

        self.knn = knn
        self.top_usuarios_sim_por_u = indices
        self.distancias_top_usuarios_sim_por_u = distancias
        self.p_especs = self.parametros_especificos()

    def get_vetor_usuario(self, usuario_alvo: int) -> np.ndarray:
        """Este método retorna um vetor de 0 e 1's dos itens que o usuário acessou

        Args:
            usuario_alvo (int): id do usuário alvo

        Returns:
            matriz: vetor do usuario
        """
        max_itens_ajustado = self.max_itens_ajustado
        vetor_usuario = np.zeros((1, max_itens_ajustado), dtype=np.int8)
        hash_itens = self.hash_itens
        for item_id in self.memoria_acessos[usuario_alvo]:
            cod_item = hash_itens.get(item_id, max_itens_ajustado)
            if cod_item < max_itens_ajustado:
                vetor_usuario[0, cod_item] = 1
        return vetor_usuario

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        if acesso.id_usuario not in self.hash_users:
            novos_itens = self._recomendar_usuario_nao_ajustado(acesso)
        else:
            novos_itens = self._recomendar_usuario_ajustado(acesso)
        return self._processar_recomendacoes(acesso.id_item, novos_itens)

    def _recomendar_usuario_nao_ajustado(self, acesso: Acesso) -> Dict[int, float]:
        if acesso.id_usuario not in self.memoria_acessos:
            return {}

        if self.knn is None:
            return {}

        vetor = self.get_vetor_usuario(acesso.id_usuario)
        distancias, l_usuarios_sim = self.knn.kneighbors(vetor)
        top_users = l_usuarios_sim[0][1:]
        distancias = distancias[0][1:]

        itens_lidos_usuario = set(self.memoria_acessos[acesso.id_usuario].keys())
        if not self.rec_alvo:
            itens_lidos_usuario.add(acesso.id_item)

        return self._calcular_novos_itens(
            top_users, distancias, itens_lidos_usuario, acesso
        )

    def _recomendar_usuario_ajustado(self, acesso: Acesso) -> Dict[int, float]:
        usuario_alvo = acesso.id_usuario
        novo_id_usuario = self.hash_users[usuario_alvo]

        assert (
            self.top_usuarios_sim_por_u is not None
        ), "Erro top_usarios_sim_por_u é None"
        assert (
            self.distancias_top_usuarios_sim_por_u is not None
        ), "Erro distancias_top_usarios_sim_por_u é None"
        top_users = self.top_usuarios_sim_por_u[novo_id_usuario][1:]
        distancias = self.distancias_top_usuarios_sim_por_u[novo_id_usuario][1:]

        itens_lidos_usuario = set(self.memoria_acessos[usuario_alvo].keys())
        if not self.rec_alvo:
            itens_lidos_usuario.add(acesso.id_item)

        return self._calcular_novos_itens(
            top_users, distancias, itens_lidos_usuario, acesso
        )

    def _calcular_novos_itens(
        self,
        top_users: List[int],
        distancias: List[float],
        itens_lidos_usuario: set,
        acesso: Acesso,
    ) -> Dict[int, float]:
        novos_itens = {}
        ts_min = acesso.ts_corrente - self.lim_tempo
        user_ids_top_u = [self.hash_users.inverse[u] for u in top_users]
        for user_id, distancia in zip(user_ids_top_u, distancias):
            for item_id, ts_leitura in self.memoria_acessos[user_id].items():
                if item_id in itens_lidos_usuario or ts_leitura < ts_min:
                    continue
                if item_id not in novos_itens:
                    novos_itens[item_id] = [0, 0]
                novos_itens[item_id][0] += 1.0 - distancia
                novos_itens[item_id][1] += 1
                if self.modo == 1 and len(novos_itens) >= self.n_recs:
                    break  # modo First

        if self.modo == 3:  # modo Mean
            # calculando a média dos pesos, para que itens populares não seitem_idjam favorecidos
            for item_id, (soma_pesos, n_pesos) in novos_itens.items():
                novos_itens[item_id] = soma_pesos / n_pesos
        else:  # modo Sum ou First
            for item_id, (soma_pesos, _) in novos_itens.items():
                novos_itens[item_id] = soma_pesos
        return novos_itens

    def _processar_recomendacoes(
        self, item_alvo: int, novos_itens: Dict[int, float]
    ) -> List[int]:
        def get_pesos(item: int) -> float:
            return novos_itens.get(item, 0.0)

        top_itens = nlargest(self.n_tops, novos_itens, key=get_pesos)

        s_n_recs = self.n_recs
        if self.aleatorio and len(top_itens) > s_n_recs:
            l_recs = self.escolha_aleatoria(top_itens, top_itens.index)
        else:
            l_recs = top_itens[:s_n_recs]

        return self.pos_proces_l_rec(item_alvo, l_recs)

    def start_recs(
        self, acesso: Acesso, ctxto_u: ContextoUsuario
    ) -> Generator[int, None, None]:
        if acesso.id_usuario not in self.hash_users:
            dic_recs = self._recomendar_usuario_nao_ajustado(acesso)
        else:
            dic_recs = self._recomendar_usuario_ajustado(acesso)
        for item in sorted(dic_recs, key=lambda x: dic_recs[x], reverse=True):
            yield item
