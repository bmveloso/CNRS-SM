#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Modelos Markovianos """
from typing import List
from modelos_estocasticos.modelo_estocastico import ModeloEstocastico


class ModeloMarkoviano(ModeloEstocastico):
    """Classe que define um modelo Markoviano"""

    def __init__(
        self,
        ordem: int,
        qtd_instantes: int,
    ) -> None:
        """Este método inicializa um modelo Markoviano.

        Args:
            ordem (int): A ordem do modelo
            qtd_instantes (int): o valor máximo de instantes que devem ser considerados, 
                restrição: qtd_instantes >= ordem + 1
        """
        nome = f"Modelo Markoviano de {ordem}a Ordem"
        sigla = f"2-MM-{ordem}"
        if qtd_instantes <= ordem:
            qtd_instantes = ordem + 1
        if qtd_instantes == (ordem + 1):
            nome += " tempo-Invariante"
            sigla += "-I"
        else:
            nome += " tempo-Variante"
            sigla += "-V"
        self.ordem = ordem

        super().__init__(nome, sigla, qtd_instantes)
        self.iniciar_matrizes()

    def get_num_params(self, instante: int) -> int:
        return self.qtd_categorias ** min(instante, self.ordem)

    def get_parametro(self, sessao: List[int], categoria_alvo: int) -> int:
        max_categorias = self.qtd_categorias
        p = 0
        for i in range(min(len(sessao), self.ordem)):
            p += sessao[-i-1] * max_categorias**(i)
        return p

    def get_graus_liberdade(self) -> int:
        df = 0
        i = 0
        qtd_categorias = self.qtd_categorias
        ordem = self.ordem
        for o in range(self.ordem):
            df += (qtd_categorias - 1) * qtd_categorias**o
            i += 1
        num_max_parametros = qtd_categorias**ordem
        while i < self.qtd_instantes:
            df += (qtd_categorias - 1) * num_max_parametros
            i += 1
        return df
