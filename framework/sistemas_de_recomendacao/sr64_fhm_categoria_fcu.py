#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Sistemas de Recomendação de Filtragem Híbrida 
baseados em Categoria e Colaboração de Usuários."""

from typing import Dict, List, Set, Tuple
from heapq import nlargest
from scipy.sparse import coo_matrix
from sklearn.neighbors import NearestNeighbors
import numpy as np
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class SRHFCatFCU(SistemaRecomendacao):
    """
    Classe que define o sistema de recomendação híbrido baseado em filtragem colaborativa de 
    usuário e categoria

    Args:
        itens (Itens): lista dos itens do jornal;
        n_recs (int, optional): número de itens a recomendar. 
            Defaults to N_REC_JOA;
        n_tops (int, optional): número de itens a manter na memória. 
            Defaults to N_REC_JOA;
        rec_alvo (bool, optional): se permite recomendar o item alvo.
            Defaults to False;
        lim_sim_min (float, optional): limite de similaridade mínima para considerar um vizinho.
        n_vizinhos (int, optional): número de vizinhos a serem considerados.
        modo (int, optional): modo de funcionamento, valores:
            1 sem pos_normalizacao, sem restrição,
            2 com pos_normalizacao, sem restrição,
            3 sem pos_normalizacao, com restrição.
        # a pós normalização alterar os pesos dos itens de acordo com a frequencia do usuário
        # a restrição é para recomendar somente itens da mesma categoria do item alvo
    """

    def __init__(
        self,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
        lim_sim_min: float = 0.3,
        n_vizinhos: int = 100,
        modo: int = 1,
    ):
        nome = "Filtragem Híbrida;Monolítico;Categoria;Usuário"
        alias = (
            f"61-FHM+FCU_NR{n_recs}_NT{n_tops}"
            f"{'_A' if n_tops > n_recs else ''}{'_RA' if rec_alvo else ''}"
        )
        aleatorio = n_tops > n_recs
        self.hash_usuarios: Dict[int, int] = {}

        # [0] lista itens, [1] dicionario de frequecia nas categorias
        self.acessos: Dict[int, Set[int]] = {}
        self.freq_categorias: Dict[int, Dict[int, int]] = {}

        self.n_usuarios: int = 0
        self.max_usuarios_ajustados: int = 0

        self.knn = None
        self.n_vizinhos = n_vizinhos
        self.lim_sim_min = lim_sim_min
        self.distancia_max = 1.0 - lim_sim_min

        self.top_usuarios_sim_por_u = None
        self.distancias_top_usuarios_sim_por_u = None

        self.n_categs = ContextoTeste.get_instance().get_qtd_categorias()

        # if modo == 1
        self.pos_normalizacao: bool = False
        self.restrito: bool = False
        if modo == 2:
            self.pos_normalizacao = True
        if modo == 3:
            self.restrito = True

        p_e = (
            f"lim_sim_min:{self.lim_sim_min}, "
            f"n_vizinhos:{self.n_vizinhos}, "
            f"métrica:cosine, "
            f"n_categs:{self.n_categs}, "
            f"pos_normalizacao:{self.pos_normalizacao}, "
            f"restrito:{self.restrito}"
        )
        self.get_categoria = ContextoTeste.get_instance().itens.get_categoria

        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e)

    def __str__(self) -> str:
        return (
            f"[{self.nome.upper()} "
            f"(n_recs:{self.n_recs} "
            f"n_top_itens:{self.n_tops} "
            f"aleatorio:{self.aleatorio} "
            f"lim_sim_min:{self.lim_sim_min} "
            f"n_vizinhos:{self.n_vizinhos} "
            f"métrica:cosine "
            f"n_categs:{self.n_categs} "
            f"pos_normalizacao:{self.pos_normalizacao} "
            f"restrito:{self.restrito})]"
        )

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        item_alvo = acesso.id_item
        categoria_item = acesso.categoria_item
        usuario_alvo = acesso.id_usuario

        s_hash_usuarios = self.hash_usuarios
        if usuario_alvo not in s_hash_usuarios:
            s_hash_usuarios[usuario_alvo] = self.n_usuarios
            self.n_usuarios += 1
        id_usuario = s_hash_usuarios[usuario_alvo]

        s_itens_acessos = self.acessos
        s_freq_categorias = self.freq_categorias
        if id_usuario not in s_itens_acessos:
            s_itens_acessos[id_usuario] = set()
            s_freq_categorias[id_usuario] = {}

        s_itens_acessos[id_usuario].add(item_alvo)
        dic_freq_cat = s_freq_categorias[id_usuario]
        if categoria_item not in dic_freq_cat:
            dic_freq_cat[categoria_item] = 1
        else:
            dic_freq_cat[categoria_item] += 1

    def mapear_pares(self) -> Tuple[Tuple[int], Tuple[Tuple[int], Tuple[float]]]:
        """Este método mapeia os pares de usuários e categoria

        Returns:
            Tuple[Tuple[int], Tuple[Tuple[int], Tuple[int]]]: ratings por pares de usuários e categorias.
        """
        res = []
        res_append = res.append
        for usuario, dic_freq_cat in self.freq_categorias.items():
            sum_f = float(sum(dic_freq_cat.values()))
            for categoria, frequencia in dic_freq_cat.items():
                res_append((usuario, categoria, frequencia / sum_f))

        usuarios, categorias, ratings = zip(*res)  # inverso da função zip
        return (ratings, (usuarios, categorias))

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        s_n_max_usuarios = self.n_usuarios

        matriz_esparsa_u_c = coo_matrix(
            self.mapear_pares(),
            shape=(s_n_max_usuarios, self.n_categs),
            dtype=np.float32,
        )
        # matriz_esparsa_itens_usuarios = matriz_esparsa_itens_usuarios.sign()
        # a operação de sinal para remover acessos duplicados que se somam não é mais necessária,
        # pois estamos tomando cuidado na inserção de dados para não ter acessos repetidos

        knn = NearestNeighbors(
            metric="cosine",
            algorithm="brute",
            n_neighbors=self.n_vizinhos,
            n_jobs=1,
        )
        knn.fit(matriz_esparsa_u_c)
        distancias, indices = knn.kneighbors(matriz_esparsa_u_c)

        self.max_usuarios_ajustados = s_n_max_usuarios
        self.knn = knn
        self.top_usuarios_sim_por_u = indices
        self.distancias_top_usuarios_sim_por_u = distancias

    def get_vetor_usuario(self, usuario_alvo: int):
        """Este método retorna um vetor de 0 e 1's das categorias que o usuário acessou

        Args:
            usuario_alvo (int): id do usuário alvo

        Returns:
            matriz: vetor do usuario
        """
        vetor_usuario = np.zeros((1, self.n_categs), dtype=np.float32)
        dic_freq_cat = self.freq_categorias[usuario_alvo]
        sum_f = float(sum(dic_freq_cat.values()))
        for categoria, frequencia in dic_freq_cat.items():
            vetor_usuario[0, categoria] = frequencia / sum_f
        return vetor_usuario

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        if acesso.id_usuario not in self.hash_usuarios:
            return []

        id_usuario = self.hash_usuarios[acesso.id_usuario]
        item_alvo = acesso.id_item
        top_itens = self._obter_top_itens(id_usuario, item_alvo)

        return self._processar_lista_recomendacoes(id_usuario, item_alvo, top_itens)

    def _obter_top_itens(self, id_usuario: int, item_alvo: int) -> Dict[int, int]:
        if id_usuario < self.max_usuarios_ajustados:
            return self._obter_top_itens_similares(id_usuario, item_alvo)
        return self._obter_top_itens_knn(id_usuario, item_alvo)

    def _obter_top_itens_similares(self, id_usuario: int, item_alvo: int) -> Dict[int, int]:
        if self.top_usuarios_sim_por_u is None:
            raise ValueError("top_usarios_sim_por_u não foi definido")
        if self.distancias_top_usuarios_sim_por_u is None:
            raise ValueError(
                "distancias_top_usuarios_sim_por_u não foi definido")

        l_usuarios_sim = self.top_usuarios_sim_por_u[id_usuario][1:]
        distancias = self.distancias_top_usuarios_sim_por_u[id_usuario][1:]

        return self._calcular_freq_itens(l_usuarios_sim, distancias, id_usuario, item_alvo)

    def _obter_top_itens_knn(self, id_usuario: int, item_alvo: int) -> Dict[int, int]:
        s_knn = self.knn
        if s_knn is None:
            raise ValueError("knn ainda não foi justado")

        vetor_usuario_alvo = self.get_vetor_usuario(id_usuario)
        distancias, l_usuarios_sim = s_knn.kneighbors(vetor_usuario_alvo)
        l_usuarios_sim = l_usuarios_sim[0]
        distancias = distancias[0]

        return self._calcular_freq_itens(l_usuarios_sim, distancias, id_usuario, item_alvo)

    def _calcular_freq_itens(
        self,
        l_usuarios_sim: List[int],
        distancias: List[float],
        id_usuario: int,
        item_alvo: int
    ) -> Dict[int, int]:
        freq_itens = {}
        s_acessos = self.acessos
        itens_usuario_alvo = s_acessos[id_usuario]
        itens_usuario_alvo.add(item_alvo)
        d_max = self.distancia_max
        categoria_item_atual = self.get_categoria(item_alvo)

        for u_vizinho, distancia in zip(l_usuarios_sim, distancias):
            if distancia > d_max:
                break
            itens_vizinho = s_acessos[u_vizinho]
            itens_nao_vistos = itens_vizinho - itens_usuario_alvo
            for item_novo in itens_nao_vistos:
                if self._filtrar_item(item_novo, categoria_item_atual):
                    continue
                if item_novo not in freq_itens:
                    freq_itens[item_novo] = 1
                else:
                    freq_itens[item_novo] += 1

        return freq_itens

    def _filtrar_item(self, item: int, categoria_item_atual: int) -> bool:
        if self.restrito:
            categoria_item = self.get_categoria(item)
            return categoria_item != categoria_item_atual
        return False

    def _processar_lista_recomendacoes(
        self,
        id_usuario: int,
        item_alvo: int,
        freq_itens: Dict[int, int]
    ) -> List[int]:
        if self.pos_normalizacao:
            freq_itens = self._aplicar_normalizacao(freq_itens, id_usuario)

        def get_pesos(item: int) -> int:
            return freq_itens.get(item, 0)
        top_itens = nlargest(self.n_tops, freq_itens, key=get_pesos)

        return self._selecionar_recomendacoes(item_alvo, top_itens)

    def _aplicar_normalizacao(self, freq_itens: Dict[int, int], id_usuario: int) -> Dict[int, int]:
        dic_categorias_get = self.freq_categorias[id_usuario].get
        freq_itens_normalizado = {}

        for item_novo, frequencia in freq_itens.items():
            categoria = self.get_categoria(item_novo)
            valor = dic_categorias_get(categoria, 0)
            freq_itens_normalizado[item_novo] = valor * frequencia

        return freq_itens_normalizado

    def _selecionar_recomendacoes(self, item_alvo: int, top_itens: List[int]) -> List[int]:
        s_n_recs = self.n_recs
        if self.aleatorio and len(top_itens) > s_n_recs:
            l_recs = self.escolha_aleatoria(top_itens, top_itens.index)
        else:
            l_recs = top_itens[:s_n_recs]

        return self.pos_proces_l_rec(item_alvo, l_recs)
