#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos recomendadores não-personalizados baseados em Popularidade"""

from abc import abstractmethod
from heapq import nlargest
from typing import Dict, Generator, Iterator, List, Optional, Tuple
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA
from auxiliares.my_decorators import pre_processor_recs
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class SRPopularidade(SistemaRecomendacao):
    """Classe do Sistema de Recomendação Não-Personalizado de Popularidade dos Itens.
    Esta versão é ajustada uma única vez e mantém a lista de itens mais populares."""

    def __init__(
        self,
        nome: str = "Não-Personalizado;Popularidade;Sem Reajustes;Sem Decaimento",
        alias: Optional[str] = None,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
    ) -> None:
        """Esta classe define o Sistema de Recomendação Não-Personalizado de Popularidade

        Args:
            nome (str, optional): nome do sistema.
                Defaults to "Não-Personalizado;Popularidade;Sem Reajustes;Sem Decaimento;".
            alias (str): alias do sistema de recomendação para o teste
            n_recs (int, optional): Número de itens para recomendar. Defaults to N_REC_JOA.
            n_tops (int, optional): Número de itens para manter na memória. Defaults to N_REC_JOA.
            rec_alvo (bool, optional): Permitir recomendar o próprio item alvo. Defaults to False.
        """
        # Contagem de acessos aos itens
        self.acessos: Dict[int, int] = {}
        # Para acesso O(1) à posição dos itens
        self._top_itens_map: Dict[int, int] = {}

        # ATENÇÃO: CASO n_tops > n_recs, o sistema é aleatório!!!
        aleatorio = n_tops > n_recs

        p_e = self.get_parametros_especificos() or ""
        if alias is None:
            alias = (
                f"10-POP_NR{n_recs}_NT{n_tops}"
                f"{'_A' if aleatorio else ''}{'_RA' if rec_alvo else ''}"
            )
        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e)

    @abstractmethod
    def get_parametros_especificos(self) -> str:
        """Este método deve gerar uma string com os parametros especificos do sistema de
        popularidade"""

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        item = acesso.id_item
        self.acessos[item] = self.acessos.get(item, 0) + 1

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        self.top_itens = nlargest(
            self.n_tops, self.acessos, key=lambda item: self.acessos[item]
        )
        # Atualiza o dicionário de índices para acesso O(1)
        self._top_itens_map = {item: idx for idx, item in enumerate(self.top_itens)}

    def acumular_lista(self, d_itens: Iterator[Tuple[int, int]]) -> None:
        """Este método acumula a popularidade dos itens de
        um dicionario de itens e contagem de acesso."""
        for item_id, v in d_itens:
            if v > 0:
                self.acessos[item_id] = self.acessos.get(item_id, 0) + v
        self.ajustar(None, None)  # type: ignore

    @pre_processor_recs
    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        if self.aleatorio and len(self.top_itens) > self.n_recs:
            l_recs = self.escolha_aleatoria(self.top_itens, lambda i: self.acessos[i])
        else:
            l_recs = self.top_itens[: self.n_recs]

        return self.pos_proces_l_rec(acesso.id_item, l_recs)

    def start_recs(
        self, acesso: Acesso, ctxto_u: ContextoUsuario
    ) -> Generator[int, None, None]:
        """Gera recomendações de forma sequencial, utilizando todos os itens em top_itens"""
        yield from self.top_itens

    def posicao_item(self, item_alvo: int, max_value: int = 999_999) -> int:
        """
        Este método retorna a posição do item na lista de itens mais populares.

        Args:
            item_alvo (int): id do item alvo
            max_value (int, optional): maior valor que deve ser considerado.
                Defaults to 999.999.

        Returns:
            int: posicao do item na lista de itens mais populares
        """
        return self._top_itens_map.get(item_alvo, max_value)

    def score_pop_item(self, item_alvo: int) -> float:
        """Este método retorna o score de popularidade do item alvo.

        Args:
            item_alvo (int): id do item alvo

        Returns:
            float: score de popularidade do item alvo
        """
        total = len(self.acessos)
        if total == 0:
            return 0.0

        indice = self._top_itens_map.get(item_alvo, total)  # Busca O(1)
        return (total - indice) / float(total)

    def item_e_popular(self, item_alvo: int, pop_k: Optional[int] = None) -> bool:
        """Este método retorna se o item alvo é popular ou não.

        Args:
            item_alvo (int): id do item alvo
            pop_k (Optional[int], optional): limiar de popularidade a ser considerado.
                Defaults to None.

        Returns:
            bool: retorna se o item alvo é popular ou não
        """
        if pop_k is None:
            return item_alvo in self._top_itens_map  # Acesso O(1)
        return self._top_itens_map.get(item_alvo, pop_k) < pop_k
