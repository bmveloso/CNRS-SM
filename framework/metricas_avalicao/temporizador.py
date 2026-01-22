#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define as classes de objetos: Timer e TimerError"""

from os import path
import time
from typing import List

from auxiliares.contexto_teste import ContextoTeste
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class TimerError(Exception):
    """A custom exception used to report errors in use of Timer class"""


class Temporizador:
    """
    Uma classe temporizador, util para medir o tempo de execução de determinada funcionalidade.
    No projeto, esta classe é utilizada para medir o tempo de execução dos métodos de recomendação.

    Raises:
        TimerError: se o temporizador for iniciado duas vezes sem ser parado 
            ou se for parado sem ser iniciado
    """
    timers = {}

    def __init__(
        self,
        nome=None,
        texto="Elapsed time: {:0.4f} seconds",
        logger=print,
    ):
        self._tempo_inicio = None
        self.nome = nome
        self.texto = texto
        self.logger = logger

        if nome:
            self.timers.setdefault(nome, 0)

    def iniciar(self):
        """Este método inicia o temporizador"""
        if self._tempo_inicio is not None:
            raise TimerError("Timer is running. Use .stop() to stop it")

        self._tempo_inicio = time.perf_counter()

    def finalizar(self):
        """Este método finaliza o temporizador"""
        if self._tempo_inicio is None:
            raise TimerError("Timer is not running. Use .start() to start it")

        elapsed_time = time.perf_counter() - self._tempo_inicio
        self._tempo_inicio = None

        if self.logger:
            self.logger(self.texto.format(elapsed_time))
        if self.nome:
            self.timers[self.nome] += elapsed_time

        return elapsed_time


def salvar_metricas_tempo(
    sis_recs: List[SistemaRecomendacao],
    ctxto_teste: ContextoTeste,
    dir_saida: str = "./resultados/metricas/"
):
    """Este método salva as métricas de tempo de execução dos sistemas de recomendação

    Args:
        sis_recs (List[SistemaRecomendacao]): lista de sistemas de recomendação
        nome_experimento (str): nome do experimento
    """
    grupo = ctxto_teste.grupo
    arq_metrica = f"{dir_saida}tempos execucao {grupo}.csv"
    metadados_experimento = ctxto_teste.metadados_experimento()
    metodo = "a" if path.isfile(arq_metrica) else "w"
    with open(arq_metrica, metodo, encoding="utf-8") as arquivo_saida:
        escrever = arquivo_saida.write
        if metodo == "w":
            cabecalho = (
                # dados do experimento
                "data_execucao;nome_experimento;grupo;etapa;fold;reajuste;"
                # metadados do sistema de recomendação
                "alias_sr;abordagem_sr;nivel_1;nivel_2;nivel_3;"
                "n_recs;n_tops;aleatorio;rec_alvo;parametros_especificos;"
                # dados da avaliação
                "acu_soma;acu_num;acu_media;"
                "aju_soma;ajus_num;aju_media;"
                "rec_soma;rec_num;rec_media\n"
            )
            escrever(cabecalho)
        for sis_rec in sis_recs:
            aux = (
                # dados do experimento
                f"{metadados_experimento};"
                # metadados do sistema de recomendação
                f"{sis_rec.alias};"
                f"{sis_rec.get_atribs()};"
                # dados da avaliação
                f"{sis_rec.resumo_tempos()}\n"
            )
            sis_rec.limpar_tempos()
            escrever(aux)
