#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe do Sistema de Recomendação do Jornal Online A."""

import csv
from typing import Generator, List
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_inicializacao import gerar_acesso_ctxto_u
from auxiliares.funcoes_uteis import refaz_lista_inteiros
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class SRJOA(SistemaRecomendacao):
    """Classe que implementa o sistema de recomendação do Jornal Online A"""

    def __init__(self) -> None:
        # somente contagem de acessos na memoria
        self.carregar_recs = None
        self.ts_min = None

        self.time_stamp = None
        self.user_id = None
        self.item_id = None
        self.recs = None
        self.ajuste_inicial: bool = True

        super().__init__("Baseline;Rec JOA;;", "04-JOA_NR4")

    def read_recs(self, nome_arquivo_recs: str) -> Generator[int, None, None]:
        """Carrega os dados time_stamp, user_id, item_id e recs do arquivo de recomendação

        Args:
            nome_arquivo_recs (str): Nome do arquivo de base de recomendação

        Yields:
            Generator[int, None, None]: caso haja dados, retorna o time_stamp carregado
        """
        ctxto_t = ContextoTeste.get_instance()
        itens = ctxto_t.itens
        filtro = ctxto_t.filtro_acessos

        with open(nome_arquivo_recs, "r", encoding="utf-8") as arquivo_itens:
            leitor = csv.reader(arquivo_itens, delimiter=";")
            next(leitor, None)  # Pula o cabeçalho

            for list_linha in leitor:
                acesso, ctxto_u = gerar_acesso_ctxto_u(list_linha, itens)
                if not filtro.acesso_valido(acesso, ctxto_u):
                    continue

                self.time_stamp = int(list_linha[0])
                self.user_id = int(list_linha[1])
                self.item_id = int(list_linha[2])
                self.recs = refaz_lista_inteiros(list_linha[7])

                yield self.time_stamp

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        if self.ts_min and self.carregar_recs:
            try:
                self.ts_min = next(self.carregar_recs)
            except StopIteration:
                return

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        if self.ajuste_inicial:
            # print("ajustando o arquivo de recomendação")
            self.carregar_recs = self.read_recs(ctxt_test.nome_arq_recs)
            self.ts_min = next(self.carregar_recs)
            self.ajuste_inicial = False

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        if (
            self.time_stamp != acesso.ts_corrente
            or self.user_id != acesso.id_usuario
            or self.item_id != acesso.id_item
        ):
            raise ValueError("Erro na validação dos dados de recomendação.")

        # não é preciso fazer uma quarta verificação em cima da lista de recomendação
        # pois se os três primeiros params estiver ok, o quarto vai estar certo.
        return self.recs  # type: ignore
