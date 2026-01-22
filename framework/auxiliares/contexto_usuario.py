#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe ContextoUsuario no padrão Singleton"""

from typing import Optional


class ContextoUsuario:  # As Singleton
    """Classe que define o contexto de cada acesso de um usuário"""

    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(
        self,
        n_acesso: int,
        qtd_acessos: int,
        n_sessao: int,
        qtd_sessoes: int,
        prox_item_id: Optional[int],
        prox_ts: Optional[int],
    ):
        """Método contrutor de um objeto ContextoUsuario.

        Args:
            n_acesso (int): número do acesso corrente do usuário.
            qtd_acessos (int): número total de acessos do usuário.
            n_sessao (int): número da sessão atual do usuário.
            qtd_sessoes (int): número total de sessões do usuário.
            prox_item_id (int): id do próximo item, valor nulo se não houver,
            prox_ts (int): timestamp da próxima leitura, valor nulo se não houver
        """
        self.n_acesso = n_acesso
        self.qtd_acessos = qtd_acessos
        self.n_sessao = n_sessao
        self.qtd_sessoes = qtd_sessoes
        self.prox_item_id = prox_item_id
        self.prox_ts = prox_ts

    def __str__(self) -> str:
        return (
            f"acessos:{self.n_acesso}/{self.qtd_acessos}, "
            f"sessões:{self.n_sessao}/{self.qtd_sessoes}, "
            f"ts+1:{self.prox_ts}, "
            f"itemID+1:{self.prox_item_id}"
        )

    @classmethod
    def get_instance(cls):
        """
        Este método retorna a instância única da classe.

        Returns:
            ContextoUsuario: a instância atual da classe.
        """
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
