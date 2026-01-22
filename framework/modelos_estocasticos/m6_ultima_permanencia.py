#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Modelos de Duração da Última Permanência"""
from typing import List
from modelos_estocasticos.modelo_funcao_passado import ModeloFuncaoPassado


class ModeloUltimaPermanencia(ModeloFuncaoPassado):
    """Classe que define um modelo de duração da última permanência"""

    def __init__(
        self,
        qtd_instantes: int,
        restricao: int = 0
    ) -> None:
        nome = "Modelo de Última Permanência na Categoria"
        sigla = "6-UP"
        super().__init__(nome, sigla, qtd_instantes, restricao)

    def get_parametro(self, sessao: List[int], categoria_alvo: int) -> int:
        tam = len(sessao)
        if tam == 0:
            return 0
        duracao = 0
        visitado = False
        for i in range(tam-1, -1, -1):
            if sessao[i] == categoria_alvo:
                duracao += 1
                visitado = True
            elif visitado:
                break
        return min(duracao, self.get_num_params(tam) - 1)
