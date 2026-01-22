#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Modelos por Tempo de Permanência"""
from typing import List
from modelos_estocasticos.modelo_funcao_passado import ModeloFuncaoPassado


class ModeloTempoPermanencia(ModeloFuncaoPassado):
    """Classe que define um modelo de tempo de permanencia"""

    def __init__(
        self,
        qtd_instantes: int,
        restricao: int = 0
    ) -> None:
        nome = "Modelo de Tempo de Permanência na Categoria"
        sigla = "5-TP"
        super().__init__(nome, sigla, qtd_instantes, restricao)

    def get_parametro(self, sessao: List[int], categoria_alvo: int) -> int:
        tam = len(sessao)
        m = min(tam, self.max_parametros-1)
        duracao = 0
        for i in range(tam-1, tam-m-1, -1):
            if sessao[i] == categoria_alvo:
                duracao += 1
            else:
                break
        return duracao
