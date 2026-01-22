#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Modelos de Leituras Após Mudança"""
from typing import List
from modelos_estocasticos.modelo_funcao_passado import ModeloFuncaoPassado


class ModeloLeiturasPosMudanca(ModeloFuncaoPassado):
    """Classe que define um modelo de leituras após mudança"""

    def __init__(
        self,
        qtd_instantes: int,
        restricao: int = 0
    ) -> None:
        nome = "Modelo Número Leituras Pós Mudança da Categoria"
        sigla = "4-LPM"
        super().__init__(nome, sigla, qtd_instantes, restricao)

    def get_parametro(self, sessao: List[int], categoria_alvo: int) -> int:
        tam = len(sessao)
        if tam == 0:
            return 0
        j = 0
        for i in range(tam):
            if sessao[i] == categoria_alvo:
                j = i+1
        return min(tam - j, self.get_num_params(tam) - 1)
