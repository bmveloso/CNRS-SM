#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Modelos de Continuidade nas Categorias"""
from typing import List
from modelos_estocasticos.modelo_estocastico import ModeloEstocastico


class ModeloContinuidade(ModeloEstocastico):
    """Classe que define um modelo de continuidade nas categorias
    Esse tipo de modelo é a base para os SRN de filtragem de categorias
    na qual a recomendação é baseada somente na categoria atual do item acessado;
    Para recomendar itens da mesma categoria, precisamos de um modelo de continuidade na categoria,
    onde a probabilidade da próxima categoria é 100% para a categoria atual e 0% para as demais.
    """

    def __init__(self) -> None:
        """Este método inicializa um modelo de continuidade."""
        nome = "Modelo de Continuidade na Categoria"

        super().__init__(nome, "0-MC-FBCat", 0)

    def get_num_params(self, instante: int) -> int:
        return 0

    def get_parametro(self, sessao: List[int], categoria_alvo: int) -> int:
        return sessao[-1]

    def get_graus_liberdade(self) -> int:
        return 0

    # Como não precisa acumular nada, sobreescrevemos o método
    def count_acesso(self, historico: List[int], instante: int, categoria: int) -> None:
        return

    # Como não precisa ajustar, sobreescrevemos o método
    def fit(self) -> None:
        return

    def get_probabilidade(self, instante: int, parametro: int, categoria: int) -> float:
        if parametro == categoria:
            return 1.0
        return 0.0

    # Como não temos matriz de contagem, sobreescrevemos o método
    def get_contagens(self, instante: int, parametro: int, categoria: int) -> int:
        return -1
