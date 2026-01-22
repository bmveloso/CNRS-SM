#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define decoradores para o projeto"""

import cProfile
import pstats
import io


def profile(fnc):
    """Decorator utilizando de cProfile para gerar profile da função ao qual é atribuído."""

    def inner(*args, **kwargs):
        prof = cProfile.Profile()
        prof.enable()
        retval = fnc(*args, **kwargs)
        prof.disable()
        str_io = io.StringIO()
        sortby = "cumulative"
        status = pstats.Stats(prof, stream=str_io).sort_stats(sortby)
        status.print_stats()
        print("\n".join(str_io.getvalue().splitlines()[:100]))
        return retval

    return inner


def pre_processor_recs(metodo):
    """Decorator para pré-processar a lista de recomendação.
    Este pre-processamento é feito para evitar que a geração de lista de recomendação seja feito
    várias vezes desnecessariamente nos casos onde o acesso e contexto é o mesmo.
    Útil principalmente para os métodos de recomendação dos sistemas de recomendação híbridos.

    Args:
        metodo (func): função que retorna a lista de recomendação
    """

    def inner(*args):
        sis_rec, acesso, ctxto_u = args
        l_recs = sis_rec.memoria_l_rec.get_l_recs(acesso)
        if l_recs is not None:
            return l_recs
        l_recs = metodo(sis_rec, acesso, ctxto_u)
        sis_rec.memoria_l_rec.atualizar(acesso, l_recs)
        return l_recs

    return inner


def cache_classificador(metodo):
    """Este decorator é utilizado para evitar que o classificador seja executado várias vezes com
    os mesmos parâmetros. Os classificadores que possuem memória de acessos para o cálculo de suas
    classificações podem gerar erraos se forem executados várias vezes com os mesmos parâmetros.

    Args:
        metodo (func): função que retorna a lista de recomendação
    """

    def inner(*args):
        classificador, acesso, ctxto_u = args
        cache = classificador.cache
        if cache is not None:
            if cache[0] == acesso.id_usuario:
                if cache[1] == acesso.id_item:
                    if cache[2] == acesso.ts_corrente:
                        return cache[3]
        retorno = metodo(classificador, acesso, ctxto_u)
        classificador.cache = (
            acesso.id_usuario,
            acesso.id_item,
            acesso.ts_corrente,
            retorno,
        )
        return retorno

    return inner
