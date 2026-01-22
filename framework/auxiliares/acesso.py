#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe Acesso no padrão Singleton"""


from typing import Tuple
from auxiliares.contexto_usuario import ContextoUsuario


class Acesso:
    """Classe que define o Acesso de um Usuário a um Item de uma Categoria em um determinado
    Instante. O Usuário será identificado pelo id_usuario. O Item será identificado pelo id_item.
    A Categoria será indetificada pelo id da categoria: categoria_item e o Instante será
    identificado pelo timestamp: ts_corrente."""

    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(
        self,
        ts_corrente: int,
        id_usuario: int,
        id_item: int,
        categoria_item: int,
    ) -> None:
        """Método construtor de um objeto Acesso.

        Args:
            id_usuario (int): identificador do usuário
            id_item (int): identificador do item
            ts_corrente (int): estampa de tempo (timestamp)
            categoria_item (int): identificador da categoria do item
        """
        self.id_usuario = id_usuario
        self.id_item = id_item
        self.ts_corrente = ts_corrente
        self.categoria_item = categoria_item

    def __str__(self) -> str:
        return f"u:{self.id_usuario} i:{self.id_item} t:{self.ts_corrente} c:{self.categoria_item}"

    def get_tripla(self) -> Tuple[int, int, int]:
        """Retorna uma tripla com os principais atributos do objeto Acesso:
        o ts_corrente, o id_usuario e o id_item."""
        return (self.ts_corrente, self.id_usuario, self.id_item)

    def get_tripla_plus(self) -> Tuple[int, int, int, int]:
        """Retorna uma tupla com os principais atributos do objeto Acesso:
        o ts_corrente, o id_usuario e o id_item + o número de acessos do usuário."""
        n_acesso = ContextoUsuario.get_instance().n_acesso
        return (self.ts_corrente, self.id_usuario, self.id_item, n_acesso)

    def get_quadrupla(self) -> Tuple[int, int, int, int]:
        """Este método retorna uma quadrupla com todos os atributos do objeto Acesso:
        o ts_corrente, o id_usuario, o id_item e a categoria_item.
        """
        return (self.ts_corrente, self.id_usuario, self.id_item, self.categoria_item)
