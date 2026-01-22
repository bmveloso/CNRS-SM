#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este é módulo principal do projeto de recomendação.
Nessa versão, os acessos são lidos um a um e os sistemas de recomendação são
treinados, testados e avaliados."""

from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List
from sys import argv, stderr, stdout
from auxiliares.acesso import Acesso
from auxiliares.constantes import MODO_TESTE, MODO_TREINO, MODO_VALIDACAO
from auxiliares.constantes import NUM_ITENS_CARREGAR_RODADA, PRINTS_LINHA
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.filtro_acessos import FiltroAcessos
from auxiliares.funcoes_inicializacao import (
    carregar_parametros,
    get_fluxo_acessos,
    get_sis_recs,
    get_metricas_unitarias,
    print_max_itens_carregados,
    print_sis_recs,
)
from auxiliares.funcoes_uteis import data_tempo_agora as dta, sftp, print_num_linhas
from auxiliares.itens import CatalogoItens
from metricas_avalicao.temporizador import Temporizador, salvar_metricas_tempo
from metricas_avalicao.unitarias.ma_intermediaria import (
    MAIntermediaria,
    salvar_resultados,
)
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao
import time

# from auxiliares.my_decorators import profile


def treinar(params: Dict[str, Any], sis_recs: List[SistemaRecomendacao]):
    """
    Este método é responsável por realizar o treinamento dos sistemas de recomendação.

    Args:
        params (Dict[str, Any]): parametros do experimento
        sis_recs (List[SistemaRecomendacao]): lista de sistemas de recomendação
    """
    print(f"\n[{dta()}] -- TREINO -- ")
    ctxt_test = ContextoTeste.get_instance()
    ultimo_ts = 0
    n_acessos_treino = 0
    print_num_linhas(n_acessos_treino, ultimo_ts)
    print()
    stdout.flush()

    itens: CatalogoItens = params["itens"]
    set_click = itens.set_click
    atualizar_categoria_sessao_u = ctxt_test.atualizar_categoria_sessao_u
    filtro_acessos: FiltroAcessos = ctxt_test.filtro_acessos

    for acesso, ctxto_u in get_fluxo_acessos(
        params["TREINO"]["arquivo_acessos"], ctxt_test.itens, filtro_acessos
    ):
        set_click(acesso.id_item)
        # acumular acesso diretamente, sem recomendar, sem avaliar
        for sis_rec in sis_recs:
            sis_rec.acumular(acesso, ctxto_u)

        atualizar_categoria_sessao_u(acesso, ctxto_u)
        ultimo_ts = acesso.ts_corrente
        n_acessos_treino += 1
        if n_acessos_treino % PRINTS_LINHA == 0:
            print_num_linhas(n_acessos_treino, ultimo_ts, stderr)

    print_num_linhas(n_acessos_treino, ultimo_ts)
    print(f"\n\n[{dta()}] --- FINALIZANDO TREINO ---")
    print_max_itens_carregados(itens, n_acessos_treino, ultimo_ts, "TREINO")
    ctxt_test.set_n_acessos_fase_atual(n_acessos_treino)

    filtro_acessos.print_resultados()
    filtro_acessos.resetar_contadores()
    stdout.flush()
    ajustar_srs(sis_recs, acesso.ts_corrente)


class ParamsError(Exception):
    """Exceção para parâmetros não encontrados"""


def get_sis_recs_avaliar(
    l_sis_recs: List[SistemaRecomendacao],
) -> List[SistemaRecomendacao]:
    """Este método retorna uma lista contendo os sistemas de recomendação que serão avaliados.

    Args:
        l_sis_recs (List[SistemaRecomendacao]): a lista de sistemas de recomendação inicial

    Returns:
        List[SistemaRecomendacao]: os sistemas de recomendação que não são utilizados
            na métricas de serendipidade
    """
    return [sr for sr in l_sis_recs if "Serend" not in sr.alias]


def salvar_metricas_avaliacao(
    metricas: List[MAIntermediaria], sis_recs: List[SistemaRecomendacao]
):
    """Este método é responsável por salvar os resultados das métricas de avaliação.

    Args:
        metricas (List[MAIntermediaria]): a lista de métricas de avaliação
        sis_recs (List[SistemaRecomendacao]): a lista de sistemas de recomendação
        reset (bool, optional): caso seja o momento de resetar todos as métricas setar esse
            parametro como True. Defaults to False.
    """
    ctxt_test: ContextoTeste = ContextoTeste.get_instance()
    msg = f"[{dta()}]\tAvaliando os resultados das métricas de avaliação .."
    print(msg, end="")
    for met in metricas:
        met.avaliar(sis_recs, ctxt_test)

    # salvando os resultados em conjunto
    if len(metricas) <= 5:
        prefixo = "ma_" + "_".join(met.nome.split()[0] for met in metricas) + "_"
    else:
        prefixo = "ma_geral_"
    salvar_resultados(metricas, sis_recs, ctxt_test, prefixo=prefixo)

    for met in metricas:
        met.resetar()
    print(". SALVOS!")
    stdout.flush()


def ajustar_srs(sis_recs: List[SistemaRecomendacao], tempo_atual: int):
    """Este método é responsável por ajustar os modelos dos sistemas de recomendação.

    Args:
        sis_recs (List[SistemaRecomendacao]): a lista de sistemas de recomendação
        tempo_atual (int): valor do tempo atual com timestamp
    """
    print(f"[{dta()}] Ajustando os {len(sis_recs)} sistemas de recomendação.")

    ctxt_test: ContextoTeste = ContextoTeste.get_instance()

    if not ctxt_test.ajuste_paralelo:
        temporizador: Temporizador = Temporizador(logger=None)
        for sis_rec in sis_recs:
            temporizador.iniciar()
            sis_rec.ajustar(tempo_atual, ctxt_test)
            sis_rec.add_tempo_ajuste(temporizador.finalizar())
    else:

        def ajustar_sistema(sis_rec):
            temporizador: Temporizador = Temporizador(logger=None)
            temporizador.iniciar()
            sis_rec.ajustar(tempo_atual, ctxt_test)
            sis_rec.add_tempo_ajuste(temporizador.finalizar())

        # execução paralela
        with ThreadPoolExecutor(max_workers=len(sis_recs)) as executor:
            executor.map(ajustar_sistema, sis_recs)
        executor.shutdown(wait=True)
    print(f"[{dta()}] Feito!")
    stdout.flush()


def recomendar_e_contabilizar(
    l_srs_aval: List[SistemaRecomendacao],
    l_metricas: List[MAIntermediaria],
    acesso: Acesso,
    ctxto_u: ContextoUsuario,
):
    """Este método é responsável por gerar as recomendações dos sistemas e contabilizar as métricas
        de avaliação a partir das recomendações.

    Args:
        l_srs_aval (List[SistemaRecomendacao]): a lista de sistemas de recomendação
        l_metricas (List[MetricaAvaliacao]): a lista de métricas de avaliação
        acesso (Acesso): o acesso atual
        ctxto_u (ContextoUsuario): o contexto do usuário
    """
    temporizador: Temporizador = Temporizador(logger=None)

    for sis_rec in l_srs_aval:
        temporizador.iniciar()
        recs = sis_rec.recomendar(acesso, ctxto_u)
        sis_rec.add_tempo_recomendacao(temporizador.finalizar())
        for met in l_metricas:
            met.contabilizar(sis_rec.get_chave(), recs, acesso, ctxto_u)


def acumular_acesso(
    l_sis_recs: List[SistemaRecomendacao], acesso: Acesso, ctxto_u: ContextoUsuario
):
    """Esta função é responsável por acumular os acessos nos sistemas de recomendação.

    Args:
        l_sis_recs (List[SistemaRecomendacao]): a lista de sistemas de recomendação
        acesso (Acesso): o acesso atual
        ctxto_u (ContextoUsuario): o contexto do usuário
    """
    temporizador: Temporizador = Temporizador(logger=None)
    for sis_rec in l_sis_recs:
        temporizador.iniciar()
        sis_rec.acumular(acesso, ctxto_u)
        sis_rec.add_tempo_acumulo(temporizador.finalizar())


def iniciar_flags_reajuste(params_modo: Dict[str, Any]) -> int:
    """Esta função é responsável por iniciar as flags de reajuste dos modelos e folds.

    Args:
        params_modo (Dict[str, Any]): dicionários de parâmetros do modo de execução

    Returns:
        int: o tempo atual

    Raises:
        ParamsError: caso não tenha os parâmetros de reajuste dos modelos e folds
    """
    ts_atual: int = params_modo["tempo_inicial"]
    if "tempo_reajuste" not in params_modo:
        raise ParamsError("TEMPO_REAJUSTE não encontrado no dict parâmetros")
    if "tempo_reajuste_folds" not in params_modo:
        raise ParamsError(
            "TEMPO_REAJUSTE_FOLDS não encontrado no dicionario de parâmetros"
        )

    reajuste = params_modo["tempo_reajuste"]
    params_modo["prox_reajuste_modelo"] = ts_atual + reajuste

    reajuste = params_modo["tempo_reajuste_folds"]
    params_modo["prox_reajuste_fold"] = ts_atual + reajuste

    return ts_atual


def conferir_tempos_reajustes(
    n_acessos: int,
    ts_atual: int,
    params_modo: Dict[str, Any],
    sis_recs: List[SistemaRecomendacao],
    metricas: List[MAIntermediaria],
    salvar_metricas: bool,
) -> None:
    """Esta função é responsável por conferir se é o momento de reajustar os modelos e folds.

    Args:
        n_acessos (int): número total de acessos até o momento
        ts_atual (int): tempo atual
        params_modo (Dict[str, Any]): dicionario de parâmetros do modo de execução
        sis_recs (List[SistemaRecomendacao]): a lista de sistemas de recomendação
        metricas (List[MAIntermediaria]): a lista de métricas de avaliação
    """
    quebra = True
    if ts_atual >= params_modo["prox_reajuste_modelo"]:
        print("")
        quebra = False
        ajustar_srs(sis_recs, ts_atual)
        while ts_atual >= params_modo["prox_reajuste_modelo"]:
            params_modo["prox_reajuste_modelo"] += params_modo["tempo_reajuste"]
    if ts_atual >= params_modo["prox_reajuste_fold"]:
        if quebra:
            print("")
        ctxt_test: ContextoTeste = ContextoTeste.get_instance()
        if salvar_metricas:
            srs_aval = get_sis_recs_avaliar(sis_recs)
            salvar_metricas_avaliacao(metricas, srs_aval)
            salvar_metricas_tempo(srs_aval, ctxt_test)
        while ts_atual >= params_modo["prox_reajuste_fold"]:
            params_modo["prox_reajuste_fold"] += params_modo["tempo_reajuste_folds"]
            ctxt_test.fold_atual += 1

        print(f"\n[{dta()}] --- FOLD {ctxt_test.fold_atual} ---")
        print_num_linhas(n_acessos, ts_atual)
        print()
        stdout.flush()


def executar(
    params: Dict[str, Any],
    sis_recs: List[SistemaRecomendacao],
    metricas: List[MAIntermediaria],
    modo: str,
    max_fold_skip: int,
) -> None:
    """Este método é responsável por executar o experimento de recomendação,
    seja no modo de teste ou validação.

    Args:
        params (Dict[str, Any]): parametros do experimento
        sis_recs (List[SistemaRecomendacao]): lista de sistemas de recomendação
        metricas (List[MAIntermediaria]): lista de métricas de avaliação
        modo (str): modo de execução do experimento
        max_fold_skip (int): número máximo de folds a serem pulados
    """
    print(f"\n[{dta()}] -- {modo} --")
    ctxt_test: ContextoTeste = ContextoTeste(modo, params)
    srs_aval: List[SistemaRecomendacao] = get_sis_recs_avaliar(sis_recs)
    ts_atual: int = iniciar_flags_reajuste(params[modo])

    n_acessos: int = 0
    print(f"\n[{dta()}] --- FOLD {ctxt_test.fold_atual} ---")
    print_num_linhas(n_acessos, ts_atual)
    print()
    stdout.flush()

    set_click = ctxt_test.itens.set_click
    atualiza_itens_tsmax = ctxt_test.itens.atualiza_itens_tsmax
    atualizar_categoria_sessao_u = ctxt_test.atualizar_categoria_sessao_u
    n_rec_feitas: int = 0
    filtro_acessos = ctxt_test.filtro_acessos

    for acesso, ctxto_u in get_fluxo_acessos(
        params[modo]["arquivo_acessos"], ctxt_test.itens, filtro_acessos
    ):
        set_click(acesso.id_item)
        ts_atual = acesso.ts_corrente
        atualiza_itens_tsmax(ts_atual)
        n_acessos += 1
        if n_acessos % PRINTS_LINHA == 0:
            print_num_linhas(n_acessos, ts_atual, stderr)
        if ctxt_test.fold_atual > max_fold_skip:
            # recomendar e contabilizar se não for o último acesso da sessão
            if ctxto_u.prox_item_id:
                recomendar_e_contabilizar(srs_aval, metricas, acesso, ctxto_u)
                n_rec_feitas += 1
            else:
                # contabilizar final sessão
                for met in metricas:
                    met.final_sessao(srs_aval, acesso, ctxto_u)
                ctxt_test.set_n_acessos_fase_atual(n_acessos)
        acumular_acesso(sis_recs, acesso, ctxto_u)
        atualizar_categoria_sessao_u(acesso, ctxto_u)
        conferir_tempos_reajustes(
            n_acessos,
            ts_atual,
            params[modo],
            sis_recs,
            metricas,
            ctxt_test.fold_atual > max_fold_skip,
        )

    print_num_linhas(n_acessos, ts_atual)
    print()
    # Linha provisória para exibir o número de acessos finais
    ajustar_srs(sis_recs, ts_atual)
    #########################################################
    salvar_metricas_avaliacao(metricas, srs_aval)
    salvar_metricas_tempo(srs_aval, ctxt_test)

    print(f"\n[{dta()}] -- FINALIZANDO {modo} --")
    print(f"\tNúmero de recomendações realizadas: {sftp(n_rec_feitas)}")
    print_max_itens_carregados(ctxt_test.itens, n_acessos, ts_atual, modo)

    filtro_acessos.print_resultados()
    filtro_acessos.resetar_contadores()
    stdout.flush()


# @profile
def main():
    """Método principal do experimento de recomendação."""

    print(f"[{dta()}] INICIO EXPERIMENTO RECOMENDAÇÃO TOTAL")
    start_time = time.time()

    parametros = carregar_parametros(argv[1], argv[2], argv[3:])
    print(f"\t{parametros['nome_experimento']}")
    print(f"\tGrupo: {parametros['grupo']}")

    if "nivel_categorias" not in parametros or parametros["nivel_categorias"] not in [
        0,
        1,
        2,
    ]:
        parametros["nivel_categorias"] = 0
    parametros["itens"] = CatalogoItens(
        parametros["arquivo_itens"],
        NUM_ITENS_CARREGAR_RODADA,
        parametros["nivel_categorias"],
    )
    # o contexto do teste deve ser inicializado antes dos SRs e das métricas para que algumas
    # variaveis importantes sejam inicializadas
    ctxt_teste = ContextoTeste(MODO_TREINO, parametros)
    sis_recs = get_sis_recs(parametros)
    # ctxt_teste.total_srs = len(sis_recs)
    print_sis_recs(sis_recs)
    stdout.flush()

    if MODO_TREINO in parametros and parametros[MODO_TREINO]["modo"] == "play":
        treinar(parametros, sis_recs)

    # Inicialização das métricas unitárias:
    metricas = get_metricas_unitarias(sis_recs)
    try:
        if MODO_TESTE in parametros and parametros[MODO_TESTE]["modo"] == "play":
            # _ = input(">\tcontinue para o teste?")
            max_fold_skip = -1
            if "max_fold_skip" in parametros[MODO_TESTE]:
                max_fold_skip = int(parametros[MODO_TESTE]["max_fold_skip"])
            executar(parametros, sis_recs, metricas, MODO_TESTE, max_fold_skip)
        if (
            MODO_VALIDACAO in parametros
            and parametros[MODO_VALIDACAO]["modo"] == "play"
        ):
            # _ = input(">\tcontinue para a validação?")
            max_fold_skip = -1
            if "max_fold_skip" in parametros[MODO_VALIDACAO]:
                max_fold_skip = int(parametros[MODO_VALIDACAO]["max_fold_skip"])
            executar(parametros, sis_recs, metricas, MODO_VALIDACAO, max_fold_skip)
    except KeyboardInterrupt:
        print(f"[{dta()}] Finalizado via ctr+c")
        opcao = input(">\t\tDigite [0] para salvar os resultados:")
        if opcao == "0":
            srs_aval = get_sis_recs_avaliar(sis_recs)
            salvar_metricas_avaliacao(metricas, srs_aval)
            salvar_metricas_tempo(srs_aval, ContextoTeste.get_instance())
            print("Dados salvos!")

    print(f"[{dta()}] Tempo total: {time.time() - start_time:.2f} segundos")
    print(f"[{dta()}] - FIM EXPERIMENTO RECOMENDAÇÃO TOTAL-")
    stdout.flush()


if __name__ == "__main__":
    main()
