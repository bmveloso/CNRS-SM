#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""
Este módulo define a classe intermediária das Métricas de Avaliação.
Classe abstrata que define os mais métodos importantes, extendendo a implementação anterior.
"""

from array import array
from collections import defaultdict
from os import path
from typing import List
from abc import abstractmethod
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class MAIntermediaria:
    """Classe Abstrata da Métricas de Avaliação Unitárias, que define mais métodos"""

    def __init__(self, nome: str, tipo: str, descricao: str, k_max: int):
        """Método construtor do objeto MAIntermediaria.

        Args:
            nome (str): nome da métrica
        """
        self.nome = nome
        self.tipo = tipo
        self.descricao = descricao
        self.k_max = k_max
        # o k máximo de recomendações a serem avaliadas, top-k recommendations

    @abstractmethod
    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        """Este método deve acumular os dados de acessos em memória"""

    @abstractmethod
    def final_sessao(
        self,
        sis_recs: List[SistemaRecomendacao],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        """Este método deve contabilizar o acesso final da sessão e pode ser
        util para contabilizar certas métricas

        Args:
            sis_rec (SistemaRecomendacao): Sistema de recomendação
            acesso (Acesso): Acesso atual
            ctxto_u (ContextoUsuario): contexto do usuário
        """

    @abstractmethod
    def avaliar(
        self, sis_recs: List[SistemaRecomendacao], ctxto_teste: ContextoTeste
    ) -> None:
        """Este método deve avaliar os sistemas de recomendação a partir dos
        dados de acessos em memória, salvando os valores em memória

        Args:
            ctxto_teste (ContextoTeste): contexto do teste
        """

    @abstractmethod
    def resetar(self) -> None:
        """Este método deve resetar os dados de acessos em memória,
        limpando todo os dados necessários para o cálculo das métricas
        """

    @abstractmethod
    def get_cabecalho(self) -> str:
        """Este método deve retornar a string de cabeçalho dos resultados
        da métrica de avaliação."""

    @abstractmethod
    def get_resultados(self, chave_sr: int) -> str:
        """Este método deve retornar os resultados da métrica de avaliação
        por sistema de recomendação.

        Args:
            chave_sr (int): Chave do sistema de recomendação
        """

    def default_list_set(self):
        """Retorna uma lista de conjuntos vazios com tamanho k_max."""
        return [set() for _ in range(self.k_max)]

    def default_list_menos_um(self):
        """Retorna um array inicializado com -1.0 de tamanho k_max."""
        return array("d", [-1.0] * self.k_max)

    def default_list_int_zeros(self):
        """Retorna um array inicializado com 0 de tamanho k_max."""
        return array("I", [0] * self.k_max)

    def default_list_float_zeros(self):
        """Retorna um array inicializado com 0 de tamanho k_max."""
        return array("d", [0.0] * self.k_max)

    def default_dict_list_set(self):
        """Retorna um dicionário de listas de conjuntos vazios."""
        return defaultdict(self.default_list_set)


def salvar_resultados(
    metricas: List[MAIntermediaria],
    sis_recs: List[SistemaRecomendacao],
    ctxto_teste: ContextoTeste,
    caminho="./resultados/metricas/",
    prefixo="ma_",
) -> None:
    """Método que salva os resultados das métricas de avaliação em um arquivo.

    Args:
        metricas (List[MAIntermediaria]): Lista de métricas de avaliação;
        sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
        ctxto_teste (ContextoTeste): objeto do contexto do teste.
    """
    caminho_arq = f"{caminho}{prefixo}_{ctxto_teste.grupo}.csv"
    meta_exp = ctxto_teste.metadados_experimento()
    metodo = "a" if path.isfile(caminho_arq) else "w"

    with open(caminho_arq, metodo, encoding="utf-8") as arq:
        if metodo == "w":
            c1 = (
                "data_execucao;nome_experimento;grupo;etapa;fold;reajuste;"
                "alias_sr;abordagem_sr;nivel_1;nivel_2;nivel_3;"
                "n_recs;n_tops;aleatorio;rec_alvo;parametros_especificos;"
            )
            c2 = ";".join(ma.get_cabecalho() for ma in metricas)
            arq.write(c1 + c2 + "\n")

        for sis_rec in sis_recs:
            chave_sr = sis_rec.get_chave()
            metadados = f"{meta_exp};{sis_rec.alias};{sis_rec.get_atribs()};"
            linha = ";".join(ma.get_resultados(chave_sr) for ma in metricas)
            arq.write(metadados + linha + "\n")
