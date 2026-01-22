#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define as classes de memória de recomendação"""

from typing import List, Optional
from auxiliares.acesso import Acesso


class MemoriaRecomendacao:
    """
    Classe que define a memória da última lista de recomendação gerada para evitar recalculos.
    Esta classe deve ser atribuída a um objeto do tipo sistema de recomendação:

    No instante (ts), 
    o usuário (id_usuario) 
    acessou o item (item_id) 
    e o sistema gerou a seguinte lista de recomendações (l_recs)"""

    def __init__(
        self,
        id_usuario: int,
        id_item: int,
        ts_corrente: int,
        l_recs: List[int]
    ) -> None:
        """Método construtor de um objeto MemoriaRecomendação.

        Args:
            id_usuario (int): identificador do usuário
            id_item (int): identificador do item
            ts_corrente (int): estampa de tempo (timestamp)
            l_recs (List[int]): lista de recomendação
        """
        self.id_usuario = id_usuario
        self.id_item = id_item
        self.ts_corrente = ts_corrente
        self.l_recs = l_recs

    def __str__(self) -> str:
        """Este método converte o objeto MemoriaRecomendacao em string"""
        return (
            f"u:{self.id_usuario} i:{self.id_item} "
            f"t:{self.ts_corrente}, l_recs:{self.l_recs}"
        )

    def get_l_recs(self, acesso: Acesso) -> Optional[List[int]]:
        """"
        Este método retornará a lista de recomendação em memória somente se 
        todos os três valores do acesso forem os mesmos que os valores 
        registrados de usuário, item e tempo.
        Caso contrário retornará None

        Args:
            acesso (Acesso): objeto acesso
        Returns:
            Optional[List[int]]: a lista de recomendação na memória ou None
        """
        if self.id_usuario != acesso.id_usuario:
            return None
        if self.id_item != acesso.id_item:
            return None
        if self.ts_corrente != acesso.ts_corrente:
            return None
        # Caso os três parametros sejam iguais, retornamos uma copia da lista em memória
        return list(self.l_recs)

    def atualizar(self, acesso: Acesso, l_recs: List[int]) -> None:
        """"
        Este método atualizará os dados em memória, 
        informações de id do usuário, id do item, tempo e a lista de recomendação.
        Args:
            acesso (Acesso): objeto acesso
            l_recs (List[int]): lista de recomendação
        """
        self.id_usuario = acesso.id_usuario
        self.id_item = acesso.id_item
        self.ts_corrente = acesso.ts_corrente
        self.l_recs = l_recs
