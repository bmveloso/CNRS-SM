#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Modelos de Categorias Independentes"""
from typing import List
from modelos_estocasticos.modelo_estocastico import ModeloEstocastico


class ModeloIndependencia(ModeloEstocastico):
    """Classe que define um modelo de independencia"""

    def __init__(self, qtd_instantes: int) -> None:
        """Este método inicializa um modelo de independencia.

        Args:
            qtd_instantes (int): o valor máximo de instantes que devem ser considerados
        """
        nome = "Modelo de Independencia"
        if qtd_instantes == 1:
            nome += " tempo-Invariante"
            sigla = "1-MI-I"
        else:
            nome += " tempo-Variante"
            sigla = "1-MI-V"

        super().__init__(nome, sigla, qtd_instantes)
        self.iniciar_matrizes()

    def get_num_params(self, instante: int) -> int:
        return 1

    def get_parametro(self, sessao: List[int], categoria_alvo: int) -> int:
        return 0

    def get_graus_liberdade(self) -> int:
        return (self.qtd_categorias - 1) * self.qtd_instantes
