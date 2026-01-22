#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Modelos por Número de Visitas"""
from typing import List
from modelos_estocasticos.modelo_funcao_passado import ModeloFuncaoPassado


class ModeloNumeroVisitas(ModeloFuncaoPassado):
    """Classe que define um modelo de número de visitas"""

    def __init__(
        self,
        qtd_instantes: int,
        restricao: int = 0
    ) -> None:
        nome = "Modelo de Número de Visitas a Categoria"
        sigla = "3-NV"
        super().__init__(nome, sigla, qtd_instantes, restricao)

    def get_parametro(self, sessao: List[int], categoria_alvo: int) -> int:
        tam = len(sessao)
        m = min(tam, self.max_parametros-1)
        soma = 0
        for i in range(tam-1, tam-m-1, -1):
            if sessao[i] == categoria_alvo:
                soma += 1
        return soma
