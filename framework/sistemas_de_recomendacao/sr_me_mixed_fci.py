#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos sistemas de recomendações que utilizam os modelos estocásticos
como pré-filtro para as recomendações"""

from copy import deepcopy
from typing import Dict, List
import numpy as np
from scipy.sparse import coo_matrix
from sklearn.neighbors import NearestNeighbors
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA, SEGUNDOS_UM_DIA, recencia_to_str
from modelos_estocasticos.modelo_estocastico import ModeloEstocastico
from sistemas_de_recomendacao.sr44_fc_item_simples import SRFCItemAjustavelSimples


class SRMEMixedFCI(SRFCItemAjustavelSimples):
    """
    Classe do sistema de recomendação que utiliza modelo estocástico de forma mista
    para filtrar as sugestões de itens a serem recomendados, implementanda para FCI.
    """

    def __init__(
        self,
        modelo_estocastico: ModeloEstocastico,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
        lim_rec: int = SEGUNDOS_UM_DIA,
        min_leituras: int = 1,
    ) -> None:
        """Esta classe define o sistema de recomendação que utiliza modelo estocástico de forma
        mista para filtrar as sugestões de itens a serem recomendados.

        Args:
            modelo (ModeloEstocastico): modelo estocástico a ser utilizado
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
        self.mod_est = deepcopy(modelo_estocastico)
        ctx_test = ContextoTeste.get_instance()
        self.hist_categ_usuario: Dict[int, List[int]] = ctx_test.hist_categ_usuario

        super().__init__(n_recs, n_tops, rec_alvo, lim_rec, min_leituras)

        self.nome = "Filtragem Colaborativa;Memória;Baseado em Itens;MixedME"
        self.alias = (
            f"44-FCI_NR{n_recs}_NT{n_tops}"
            f"{'_A' if n_tops > n_recs else ''}{'_RA' if rec_alvo else ''}"
            f"_LR{recencia_to_str(lim_rec)}_mL{min_leituras}"
            f"_{modelo_estocastico.sigla}_Mixed"
        )
        self.vizinhos_dist = None
        self.categorias_por_item = None

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        categ_post = acesso.categoria_item
        usuario = acesso.id_usuario

        # chamando o método da classe pai FCI
        super().acumular(acesso, ctxto_u)

        historico = self.hist_categ_usuario.get(usuario, [])
        self.mod_est.count_acesso(historico, len(historico), categ_post)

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

        # Retorna distâncias e índices
        distances, indices = knn.kneighbors(matriz_esparsa_i_u, return_distance=True)

        # Armazena o modelo e os resultados
        self.knn = knn
        self.vizinhos_indices = np.array(indices, dtype=np.int32)
        self.vizinhos_dist = np.array(distances, dtype=np.float32)

        # Prepara vetor de categorias para cada item codificado
        get_categoria = ContextoTeste.get_instance().itens.get_categoria
        inv_hash = self.hash_itens.inverse
        self.categorias_por_item = np.array(
            [get_categoria(inv_hash[i]) for i in range(self.vizinhos_indices.shape[0])],
            dtype=np.int32,
        )

        self.p_especs = self.parametros_especificos()

        # ajuste do modelo
        self.mod_est.fit()

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        s_hash_itens = self.hash_itens
        item_alvo = acesso.id_item

        # caso = "item não ajustado"
        if item_alvo not in s_hash_itens:
            return []
        if (
            self.vizinhos_indices is None
            or self.vizinhos_dist is None
            or self.categorias_por_item is None
        ):
            raise ValueError("Vizinhos não foram calculados (ajuste não realizado).")

        # Obtém probabilidades e converte para array NumPy
        historico = self.hist_categ_usuario.get(acesso.id_usuario, [])
        probs = self.mod_est.get_probabilidades([*historico, acesso.categoria_item])
        probs = np.array(probs, dtype=np.float32)

        novo_id_item = s_hash_itens[item_alvo]
        vizinhos = self.vizinhos_indices[novo_id_item]
        s_n_recs = self.n_recs

        if self.aleatorio and len(vizinhos) > s_n_recs:
            # Caso aleatório: seleciona aleatoriamente sem reponderar/distância
            l_recs = self.escolha_aleatoria(vizinhos, None)
        else:
            # Caso determinístico: calcula distâncias ponderadas e pega top-N
            dist_temp = self.vizinhos_dist[novo_id_item].copy()
            categorias_vizinhos = self.categorias_por_item[vizinhos]
            # Normalização vetorizada (multiplica fator de cada categoria)
            dist_temp *= probs[categorias_vizinhos]

            # Ordena de acordo com a nova distância
            if len(dist_temp) <= s_n_recs:
                top_idx = np.argsort(dist_temp)
            else:
                top_idx = np.argpartition(dist_temp, s_n_recs)[:s_n_recs]
                top_idx = top_idx[np.argsort(dist_temp[top_idx])]

            l_recs = vizinhos[top_idx].tolist()

        # revertendo os ids codificados
        l_recs = [s_hash_itens.inverse[i] for i in l_recs]

        return self.pos_proces_l_rec(item_alvo, l_recs)
