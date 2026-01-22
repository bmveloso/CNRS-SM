#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Filtragem colaborativa (itens) usando MinHash + LSH (clustering por buckets)"""

##### atenção essa implementação não foi testada/validada

from typing import Dict, Generator, List, Tuple, Set
import random
from bidict import bidict
import numpy as np
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA, SEGUNDOS_UM_DIA, recencia_to_str
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class SRFCItemMinHashClustering(SistemaRecomendacao):
    """
    Filtragem colaborativa baseada em itens usando MinHash + LSH (banding).
    Parâmetros principais:
      - n_hashes: número de funções de hash na assinatura MinHash
      - n_bands: número de bandas para LSH (n_hashes deve ser divisível por n_bands)
      - seed: semente para gerar a família de hashes
      - max_prime: primo usado no módulo das funções (escolhido automaticamente)
    """

    def __init__(
        self,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
        lim_rec: int = SEGUNDOS_UM_DIA,
        min_leituras: int = 1,
        n_hashes: int = 128,
        n_bands: int = 32,
        seed: int = 1,
    ):
        # estruturas de dados compatíveis com sua implementação
        self.hash_itens: bidict = bidict()
        self.hash_users: Dict[int, int] = {}
        self.memoria_acessos: Dict[int, Dict[int, int]] = {}

        # parâmetros de MinHash/LSH
        self.n_hashes = n_hashes
        self.n_bands = n_bands
        if n_hashes % n_bands != 0:
            raise ValueError(
                "n_hashes must be divisible by n_bands (so r = n_hashes/n_bands is integer)."
            )
        self.r = n_hashes // n_bands
        self.seed = seed
        self.max_prime = (1 << 31) - 1  # número primo grande (usar módulo seguro)
        self._gens_hashes()  # gera os pares (a,b) para as funções

        # resultados (preenchidos em ajustar)
        self.top_itens_similares_por_item = (
            None  # numpy array (n_items x n_tops) of encoded indices
        )
        self.lsh_buckets = None  # dict band_key -> list(item_cod)
        self.item_user_sets: Dict[int, Set[int]] = {}  # item_cod -> set(user_cod)

        # metadados
        self.max_itens_ajustado: int = 0
        self.max_users_ajustado: int = 0

        self.lim_rec = lim_rec
        self.min_leituras = min_leituras

        p_e = (
            f"lim_rec:{self.lim_rec}, min_leituras:{self.min_leituras}, "
            f"M[IxU]: {self.max_itens_ajustado}x{self.max_users_ajustado}, "
            f"n_hashes:{self.n_hashes}, n_bands:{self.n_bands}"
        )
        aleatorio = n_tops > n_recs
        nome = "Filtragem Colaborativa;Memória;MinHashClustering;Baseado em Itens"
        alias = (
            f"45-FCI_MinHash_NR{n_recs}_NT{n_tops}"
            f"{'_A' if n_tops > n_recs else ''}{'_RA' if rec_alvo else ''}"
            f"_LR{recencia_to_str(lim_rec)}_mL{min_leituras}"
            f"_H{n_hashes}_B{n_bands}"
        )
        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e)

    def _gens_hashes(self):
        """Gera a família de funções hash (a,b) usando seed."""
        rng = random.Random(self.seed)
        # usar coeficientes < max_prime
        self.hs_a = [rng.randrange(1, self.max_prime) for _ in range(self.n_hashes)]
        self.hs_b = [rng.randrange(0, self.max_prime) for _ in range(self.n_hashes)]

    def _minhash_signature(self, user_ids: List[int]) -> List[int]:
        """Calcula a assinatura MinHash (lista de mínimos)
        para um conjunto de user ids codificados."""
        if not user_ids:
            # return large values for empty set so that equality is rare
            return [self.max_prime] * self.n_hashes

        sig = []
        for a, b in zip(self.hs_a, self.hs_b):
            m = self.max_prime + 1
            for u in user_ids:
                # hash = (a*u + b) % P
                h = (a * u + b) % self.max_prime
                m = min(m, h)
            sig.append(m)
        return sig

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        """Mesma lógica: armazena ultima ts do usuário por item."""
        item_alvo = acesso.id_item
        usuario_alvo = acesso.id_usuario
        tempo_corrente = acesso.ts_corrente

        if item_alvo not in self.memoria_acessos:
            self.memoria_acessos[item_alvo] = {}
        self.memoria_acessos[item_alvo][usuario_alvo] = tempo_corrente

    def _filtrar_min_leituras(self, ts_min: int) -> Dict[int, List[int]]:
        """Retorna dict item_id -> list[user_id] filtrando pelo ts_min e min_leituras"""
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

    def _codificar_ids(
        self, acessos_validos: Dict[int, List[int]]
    ) -> Dict[int, List[int]]:
        """Codifica ids de items e usuarios (igual à sua lógica)."""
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

    def mapear_pares(self, ts_min: int) -> Dict[int, List[int]]:
        """Retorna acessos_codificado: item_cod -> list(user_cod)"""
        tentativas = 0
        max_tentativas = 24
        acessos_validos = {}
        while len(acessos_validos) < self.n_tops and tentativas < max_tentativas:
            acessos_validos = self._filtrar_min_leituras(ts_min)
            tentativas += 1
            ts_min -= self.lim_rec

        acessos_codificado = self._codificar_ids(acessos_validos)
        return acessos_codificado

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        """Constrói assinaturas MinHash, LSH buckets e calcula top vizinhos por item."""
        acessos_codificado = self.mapear_pares(tempo_corrente - self.lim_rec)
        n_items = len(acessos_codificado)
        if n_items == 0:
            self.top_itens_similares_por_item = np.zeros((0, 0), dtype=int)
            return

        # precompute sets e assinaturascandidates_por_item
        item_user_sets: Dict[int, Set[int]] = {}
        signatures: Dict[int, List[int]] = {}
        for item_cod, users in acessos_codificado.items():
            # garantir unicidade
            ulist = list(set(users))
            item_user_sets[item_cod] = set(ulist)
            signatures[item_cod] = self._minhash_signature(ulist)

        self.item_user_sets = item_user_sets

        # LSH: buckets por banda
        buckets: Dict[Tuple[int, int], List[int]] = (
            {}
        )  # (band_idx, band_hash) -> list of item_cod
        for item_cod, sig in signatures.items():
            for band in range(self.n_bands):
                start = band * self.r
                end = start + self.r
                band_tuple = tuple(sig[start:end])
                # band_hash: usar built-in hash sobre tuple (estável dentro do run)
                band_hash = hash(band_tuple)
                key = (band, band_hash)
                if key not in buckets:
                    buckets[key] = []
                buckets[key].append(item_cod)

        # gera candidatos por item (itens que compartilham qualquer bucket)
        candidatos_por_item: Dict[int, Set[int]] = {i: set() for i in signatures.keys()}
        for (band, band_hash), itens in buckets.items():
            if len(itens) <= 1:
                continue
            for i in itens:
                # adiciona os demais itens do mesmo bucket
                candidatos_por_item[i].update([j for j in itens if j != i])

        # para cada item, calcula Jaccard exato com candidatos e pega top n_vizinhos
        n_vizinhos = min(max(0, self.max_itens_ajustado - 1), self.n_tops)
        top_indices_matrix = np.full(
            (self.max_itens_ajustado, n_vizinhos), -1, dtype=int
        )

        for item_cod in range(self.max_itens_ajustado):
            if item_cod not in candidatos_por_item:
                continue
            cand = candidatos_por_item[item_cod]
            if not cand:
                continue
            base_set = item_user_sets.get(item_cod, set())
            # calcula jaccard
            scored = []
            for c in cand:
                other_set = item_user_sets.get(c, set())
                if not base_set and not other_set:
                    j = 0.0
                else:
                    inter = len(base_set & other_set)
                    uni = len(base_set | other_set)
                    j = inter / uni if uni > 0 else 0.0
                scored.append((j, c))
            # ordena decrescentemente por jaccard
            scored.sort(reverse=True, key=lambda x: (x[0], x[1]))
            topk = [c for (_, c) in scored[:n_vizinhos]]
            # preencher linha com índices (já estão codificados: são item_cod)
            for pos, neighbor_cod in enumerate(topk):
                top_indices_matrix[item_cod, pos] = neighbor_cod

        # Se algumas linhas ficaram com -1, túnel para 0-length etc (ok)
        self.top_itens_similares_por_item = top_indices_matrix
        self.lsh_buckets = buckets

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        """Retorna top similares ao item_alvo baseado em clusters MinHash."""
        s_hash_itens = self.hash_itens
        item_alvo = acesso.id_item

        if item_alvo not in s_hash_itens:
            return []

        novo_id_item = s_hash_itens[item_alvo]
        if self.top_itens_similares_por_item is None:
            raise ValueError("Erro: top_itens_similares_por_item é None")

        # pega vizinhos codificados (pode conter -1)
        neighbors_cod = list(self.top_itens_similares_por_item[novo_id_item])
        # filtra inválidos
        neighbors_cod = [n for n in neighbors_cod if n is not None and n >= 0]
        # mapeia para ids originais
        top_itens = [s_hash_itens.inverse[n] for n in neighbors_cod]
        s_n_recs = self.n_recs
        if self.aleatorio and len(top_itens) > s_n_recs:
            l_recs = self.escolha_aleatoria(top_itens, top_itens.index)
        else:
            l_recs = top_itens[:s_n_recs]

        return self.pos_proces_l_rec(item_alvo, l_recs)

    def start_recs(
        self, acesso: Acesso, ctxto_u: ContextoUsuario
    ) -> Generator[int, None, None]:
        """Gerador compatível com suas rotinas (inverte ids codificados)."""
        s_hash_itens = self.hash_itens
        item_alvo = acesso.id_item

        if item_alvo not in s_hash_itens:
            return

        novo_id_item = s_hash_itens[item_alvo]
        if self.top_itens_similares_por_item is None:
            raise ValueError("Erro top_itens_similares_por_item é None")

        for rec_cod in list(self.top_itens_similares_por_item[novo_id_item]):
            if rec_cod is None or rec_cod < 0:
                continue
            yield s_hash_itens.inverse[rec_cod]
