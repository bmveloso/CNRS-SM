#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""
Este módulo define a classe das Métricas de Avaliação.
Classe abstrata que define os principais métodos.
"""

from typing import List
from abc import abstractmethod
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class MetricaAvaliacao:
    """Classe Abstrata das Métricas de Avaliação que define os principais métodos"""

    def __init__(self, nome: str, arq_metrica: str):
        """Método construtor do objeto MétricaAvaliacao.

        Args:
            nome (str): nome do conjunto de métricas
            arq_metrica (str): nome do arquivo para salvar os resultados das métricas.
        Dados de memória e outros parâmetros são especificos dos filhos.
        """
        self.nome = nome
        self.arq_metrica = arq_metrica

    @abstractmethod
    def contabilizar(
        self,
        sis_rec: SistemaRecomendacao,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
        ctxto_teste: ContextoTeste,
    ) -> None:
        """Este método deve acumular os dados de acessos em memória,
        contabilizando os dados necessários para o cálculo das métricas

        Args:
            sis_rec (SistemaRecomendacao): Sistema de recomendação
            l_recs (List[int]): lista de recomendação
            acesso (Acesso): Acesso atual
            ctxto_u (ContextoUsuario): contexto do usuário
            ctxto_teste (ContextoTeste): contexto do teste
        """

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
    def salvar_resultados(
        self, sis_recs: List[SistemaRecomendacao], ctxto_teste: ContextoTeste
    ) -> None:
        """Este método deve salvar o resultado em arquivo .csv

        Args:
            ctxto_teste (ContextoTeste): Objeto do contexto do teste.
            atribs_sis_recs (List[str]): Lista de atributos dos sistemas de recomendação que deve
            conter para cada chave de SR as seguintes informações em uma unica string:
            nome do sistema_recomendação ; num_recs ; num_top ; aleatorio ; parametros_especificos
        """

    @abstractmethod
    def resetar(self) -> None:
        """Este método deve resetar os dados de acessos em memória,
        limpando todo os dados necessários para o cálculo das métricas
        """
