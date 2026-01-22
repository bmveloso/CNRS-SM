#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define funções úteis para o projeto"""

from datetime import datetime
from typing import List
from re import findall


def refaz_lista_inteiros(str_list_int: str) -> List[int]:
    """
    Este método recebe uma string de uma lista de inteiros e retorna a lista de inteiros refeita.
    Este método é utilizado para recuperar a lista de recomendações da base de dados.

    Args:
        str_list_int (str): a string da lista de inteiros a ser tratada

    Returns:
        List[int]: lista de inteiros
    """
    return list(map(int, findall(r"-?\d+", str_list_int)))


def format_num_pts(numero: int) -> str:
    """
    Este método recebe um número inteiro e retorna uma string com o número formatado
    com separadores de milhares.

    Args:
        numero (int): número inteiro a ser formatado

    Returns:
        str: sting do número formatado
    """
    return f"{numero:,}".replace(",", ".")


def fftp(numero: float, casas=2) -> str:
    """
    Formata um número float para impressão. fftp = format float to print

    Args:
        numero (float): número a ser formatado
        casas (int, optional): número de casas para arredondamento.
            Defaults to 2.

    Returns:
        str: string do número formatado
    """
    return f"{numero:_.{casas}f}".replace(".", ",").replace("_", ".")


# smart format to print
def sftp(numero, casas=2) -> str:
    """
    Este método recebe um número e retorna uma string com o número formatado
    sftp = smart format to print
    Args:
        numero (_type_): numero a ser formatado
        casas (int, optional): número de casas para arredondamento.
            Defaults to 2.

    Returns:
        str: string do número formatado
    """
    return format_num_pts(numero) if isinstance(numero, int) else fftp(numero, casas)


def data(timestamp: int) -> str:
    """
    Este método recebe um timestamp e retorna a data correspondente.

    Args:
        timestamp (int): estampa de tempo

    Returns:
        str: data correspondente ao timestamp
    """
    dias_meses = [28, 31, 30, 31]
    dia = timestamp // 86400 + 1
    mes = 2
    for dias in dias_meses:
        if dia <= dias:
            return f"2015-{mes:02d}-{dia:02d}"
        dia -= dias
        mes += 1
    return "VALOR ERRADO PASSADO NA FUNÇÃO DATA"


def hora(timestamp: int) -> str:
    """
    Este método recebe um timestamp e retorna a hora correspondente.

    Args:
        timestamp (int): estampa de tempo

    Returns:
        str: hora correspondente ao timestamp
    """
    h, m, s = (timestamp % 86400) // 3600, (timestamp % 3600) // 60, timestamp % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def print_num_linhas(cont_linha: int, timestamp: int, saida=None) -> None:
    """
    Este método imprime o número de linhas processadas até o momento.

    Args:
        cont_linha (int): contador de linhas carragadas
        timestamp (int): estampa de tempo
    """
    print(
        f"\tAcessos: {format_num_pts(cont_linha)} ({data(timestamp)} {hora(timestamp)})",
        end="\r",
        file=saida,
    )
    # sys.stdout.flush()


def div_safe(numerador: float, denominador: float) -> float:
    """
    Este método faz a divisão segura de dois valores, do numerador pelo denominador.
    Se o denominador for zero, retorna zero.

    Este método pode calcular a média de um conjunto de valores a partir de dois indicadores:
    da soma dos valores (numerador) e do total de valores (denominador).

    Args:
        numerador (float): a soma dos valores
        denominador (float): a quantidade de valores

    Returns:
        float: retorna a média dos valores
    """
    return numerador / denominador if denominador else 0.0


def arrendondamento(valor: float) -> float:
    """
    Este método arredonda um valor float para 6, 3 ou 1 casa decimal.

    Args:
        valor (float): valor a ser arredondado

    Returns:
        float: número arredondado
            caso valor == 0.0, retorna 0.0
            caso valor < 1.0, retorna 6 casas decimais
            caso valor < 10.0, retorna 3 casas decimais
            outros casos, retorna 1 casa decimal
    """
    return round(valor, 6 if valor < 1.0 else 3 if valor < 10.0 else 1)


def data_tempo_agora() -> str:
    """Este método retorna a data e hora atual como uma string formatada.

    Returns:
        str: data e hora atual padrão aaaa/mm/dd hh:mm:ss
    """
    return datetime.now().strftime("%Y/%m/%d %H:%M:%S")


def contar_casas_decimais(numero: float) -> int:
    """Este método conta o número de casas decimais de um número float."""
    return len(str(numero).split(".")[1]) if "." in str(numero) else 0
