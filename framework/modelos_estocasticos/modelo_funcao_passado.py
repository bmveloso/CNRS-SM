#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe abstrata do grupo de Modelos de funções do passado"""
from typing import List
from modelos_estocasticos.modelo_estocastico import ModeloEstocastico


class ModeloFuncaoPassado(ModeloEstocastico):
    """Classe que define os modelos de função do passado"""

    def __init__(
        self, nome: str, sigla: str, qtd_instantes: int, restricao: int = 0
    ) -> None:
        if restricao > 0:
            if qtd_instantes == (restricao + 1):
                nome += ", tempo-Invariante"
                sigla += "-I"
            else:
                nome += ", tempo-Variante"
                sigla += "-V"
            nome += f" Restrito as Ultimas {restricao} Leituras"
            sigla += f"-R{restricao}"
            self.max_parametros = restricao + 1
        else:
            self.max_parametros = qtd_instantes
            nome += ", Geral"
            sigla += "-G"

        self.restricao = restricao
        super().__init__(nome, sigla, qtd_instantes)
        self.iniciar_matrizes()

    # variacao composta, sobrescrita do método da classe pai
    def iniciar_matrizes(self, valor_inicial: int = 1) -> None:
        super().iniciar_matrizes(valor_inicial)
        categorias = self.categorias
        n_categorias = self.qtd_categorias
        get_num_params = self.get_num_params
        # Essa matriz armazenará as contagens de acessos gerais, o denominador das probabilidades
        matriz_contagens_den: List[List[List[int]]] = []

        mc_append = matriz_contagens_den.append
        for i in self.instantes:
            mc_append([])
            max_params = get_num_params(i)
            valor = n_categorias * max_params
            mc_append_2 = matriz_contagens_den[i].append
            for p in range(max_params):
                mc_append_2([])
                mc_append_3 = matriz_contagens_den[i][p].append
                for _ in categorias:
                    mc_append_3(valor)

        self.m_contagens_den = matriz_contagens_den

    def get_num_params(self, instante: int) -> int:
        return min(instante + 1, self.max_parametros)

    def get_graus_liberdade(self) -> int:
        df = 0
        restricao = self.restricao + 1
        n_categorias = self.qtd_categorias
        if restricao > 1:
            for i in self.instantes:
                df += min(i + 1, restricao) * n_categorias
        else:
            for i in self.instantes:
                df += (i + 1) * n_categorias
        return df

    def count_acesso(self, historico: List[int], instante: int, categoria: int) -> None:
        max_instantes = self.qtd_instantes
        get_parametro = self.get_parametro
        if instante >= max_instantes:
            instante = max_instantes - 1
        p = get_parametro(historico, categoria)
        self.m_contagens[instante][p][categoria] += 1
        for c in self.categorias:
            p = get_parametro(historico, c)
            self.m_contagens_den[instante][p][c] += 1

    def fit(self) -> None:
        categorias = self.categorias
        get_num_params = self.get_num_params
        m_contagens = self.m_contagens
        m_contagens_den = self.m_contagens_den
        m_probs = self.m_probabilidades

        for i in range(self.qtd_instantes):
            for p in range(get_num_params(i)):
                for c in categorias:
                    a = float(m_contagens[i][p][c])
                    b = float(m_contagens_den[i][p][c])
                    m_probs[i][p][c] = a / b

    def get_probabilidades(self, sessao: List[int]) -> List[float]:
        probabilidades = super().get_probabilidades(sessao)
        # NORMALIZACAO DAS PROBABILIDADES
        total = sum(probabilidades)
        return [p / total for p in probabilidades]
