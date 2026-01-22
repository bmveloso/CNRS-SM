#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Sistemas de Recomendação Híbridos."""

from typing import List
from abc import abstractmethod
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.constantes import N_REC_JOA
from auxiliares.acesso import Acesso
from auxiliares.contexto_usuario import ContextoUsuario
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class SRHibrido(SistemaRecomendacao):
    """Classe que representa um sistema de recomendação híbrido"""

    def __init__(
        self,
        nome: str,
        alias: str,
        SRs: List[SistemaRecomendacao],
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        aleatorio: bool = False,
        rec_alvo: bool = False,
    ):
        self.sis_recs = SRs
        p_e_ = self.get_parametros_especificos()
        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e_)

    @abstractmethod
    def get_parametros_especificos(self) -> str:
        """Este método deve gerar uma string com os parametros especificos do sistema híbrido

        Returns:
            str: descrição dos parametros especificos como string
        """

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario):
        # Acumula os acessos dos sistemas de recomendação primários
        # para que possam ser utilizados nos ajustes dos sistemas de recomendação
        # híbridos, caso necessário.
        for sr in self.sis_recs:
            sr.acumular(acesso, ctxto_u)

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste):
        # Ajusta os sistemas de recomendação primários
        # para que possam ser utilizados nos ajustes dos sistemas de recomendação
        # híbridos, caso necessário.
        for sr in self.sis_recs:
            sr.ajustar(tempo_corrente, ctxt_test)
