#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define as funções de inicialização do experimento"""

from typing import Dict, Any, Generator, List, Tuple, Union
import sys
from json import load as json_load
from auxiliares.acesso import Acesso
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_uteis import data, hora, sftp
from auxiliares.itens import CatalogoItens
from auxiliares.constantes import ALIAS_POP_SEREND, ALIAS_REC_SEREND
from auxiliares.constantes import N_ITENS_POP_REC, SEGUNDOS_UMA_HORA
from auxiliares.filtro_acessos import FiltroAcessos
from metricas_avalicao.unitarias.ma_apsi import APSi
from metricas_avalicao.unitarias.ma_cob_cat import CC
from metricas_avalicao.unitarias.ma_cob_rel import RC

# from metricas_avalicao.unitarias.ma_div_entropia import SED
from metricas_avalicao.unitarias.ma_div_extra_lista import ELD
from metricas_avalicao.unitarias.ma_div_intra_lista import ILD
from metricas_avalicao.unitarias.ma_exp_prof_distance import EPD

# from metricas_avalicao.unitarias.ma_fscore_sessao import FScore
from metricas_avalicao.unitarias.ma_hit_rate import HRu
from metricas_avalicao.unitarias.ma_inesp_serend import InespSerend
from metricas_avalicao.unitarias.ma_intermediaria import MAIntermediaria
from metricas_avalicao.unitarias.ma_mrr import MRR
from metricas_avalicao.unitarias.ma_novidade import Novidade
from metricas_avalicao.unitarias.ma_num_listas import NCL
from metricas_avalicao.unitarias.ma_personalized_distribuido import Personalized

# from metricas_avalicao.unitarias.ma_self_info import SIM
from metricas_avalicao.unitarias.ma_success import Success
from metricas_avalicao.metrica_avaliacao import MetricaAvaliacao
from metricas_avalicao.ma_acessos import MAAcessos
from metricas_avalicao.ma_memoria import MAMemoria
from metricas_avalicao.ma_sessoes import MASessoes
from metricas_avalicao.ma_classes import MAClasses

# from metricas_avalicao.unitarias.meta_dados import MD
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao
from sistemas_de_recomendacao.sr10_np_popularidade import SRPopularidade
from sistemas_de_recomendacao.sr20_np_recencia import SRRecencia


def carregar_parametros(
    params_gerais: str, params_filtro: str, params_sis_recs: List[str]
) -> Dict[str, Any]:
    """Este método é responsável por carregar os parâmetros do experimento.

    Args:
        nome_arq_params_gerais (str): nome do arquivo de parametros gerais
        nomes_arqs_params_sis_recs (List[str]): nomes dos arquivos de parametros
            dos sistemas de recomendação

    Returns:
        Dict[str, Any]: objeto contendo os parâmetros do experimento
    """
    p: Dict[str, Any] = {}  # [p]arametros
    with open(params_gerais, "r", encoding="utf8") as file:
        p = json_load(file)
    with open(params_filtro, "r", encoding="utf8") as file:
        p.update(json_load(file))
    with open(params_sis_recs[0], "r", encoding="utf8") as file:
        p.update(json_load(file))
    if "imports" not in p:
        p["imports"] = []
    if "inits" not in p:
        p["inits"] = []
    if "sis_recs" not in p:
        p["sis_recs"] = []

    for nome_arq in params_sis_recs[1:]:
        with open(nome_arq, "r", encoding="utf8") as file:
            aux = json_load(file)
            if "imports" in aux:
                p["imports"].extend(aux["imports"])
            if "inits" in aux:
                p["inits"].extend(aux["inits"])
            if "sis_recs" in aux:
                p["sis_recs"].extend(aux["sis_recs"])

    p["grupo"] = f"{p['n_teste']}-{p['n_abordagem']}-{p['subdivisao']}-{p['filtro']}"

    p["filtro_acessos"] = FiltroAcessos(p["acessos"], p["sessoes"], p["tempo_leitura"])
    return p


def get_sis_recs(params: Dict[str, Any]):
    """Este método é responsável por carregar os sistemas de recomendação

    Args:
        params (Dict[str, Any]): parâmetros do experimento

    Returns:
        list[SistemasRecomendacao]: lista de sistemas de recomendação
    """
    itens = params["itens"]
    assert isinstance(itens, CatalogoItens), "itens deve ser um CatalogoItens"
    # esses itens são utilizados no carregamento dos sistemas de recomendação

    sis_recs: List[SistemaRecomendacao] = []
    add_sr = sis_recs.append

    for str_import in params["imports"]:
        # pylint: disable-next=exec-used
        exec(str_import)
    if "inits" in params:
        for str_init in params["inits"]:
            # pylint: disable-next=exec-used
            exec(str_init)
    for str_sr in params["sis_recs"]:
        # pylint: disable-next=eval-used
        add_sr(eval(str_sr))

    n_recs_by: Dict[int, int] = {}
    # resetando chaves, pois como há sistemas híbridos não contabilizamos os internos somente os externos:
    for chave, sr in enumerate(sis_recs):
        sr.reset_chave(chave)
        n_recs_by[chave] = sr.get_num_recs_avaliar()
    params["itens"].set_dict_nrecsby(n_recs_by)

    return sis_recs


def print_sis_recs(sis_recs: List[SistemaRecomendacao]) -> None:
    """
    Este método é responsável por imprimir as informações dos sistemas de recomendação carregados

    Args:
        sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação
    """
    print("\n\tSistemas de Recomendação carregados:")
    for sr in sis_recs:
        print(f"\t\t[{sr.get_chave()} {sr.alias}] {sr.get_atribs(long=True)}")


def get_metricas_unitarias(sis_recs: List[SistemaRecomendacao]):
    """Este método é responsável por carregar as métricas de avaliação unitárias

    Args:
        sis_recs (List[SistemaRecomendacao]): lista de sistemas de recomendação

    Returns:
        list[MAIntermediaria]: métricas de avaliação
    """
    metricas: List[MAIntermediaria] = []
    k = sis_recs[0].get_num_recs_avaliar()
    m_append = metricas.append
    apsi = APSi(sis_recs, k)  # Average Popularity Score Inversed

    # m_append(MD(apsi))  # apesar de não ser métrica de avaliação, nem unitária,
    # é carregada aqui para termos esses valores por fold que são necessários para verificações

    # ACURACIA
    m_append(HRu(sis_recs, k))  # Hit Rate de Usuário
    m_append(Success(sis_recs, k))  # Sucesso
    m_append(MRR(sis_recs, k))  # Mean Reciprocal Rank
    ### m_append(FScore(sis_recs, k))  # F-Score (com precisão e revocação)
    # m_append(CTR(sis_recs, k))
    # m_append(CTRa(sis_recs, k))
    # m_append(MeanDCG(sis_recs, k))
    # as tres métricas acima são linearmente dependentes da Success

    # COBERTURA
    m_append(NCL(sis_recs, k))  # Número de Listas de Completas
    m_append(CC(sis_recs, k))  # Cobertura de Catálogo
    m_append(RC(sis_recs, k))  # Cobertura de Catálogo Ponderada

    # DIVERSIDADE
    ### m_append(SED(sis_recs, k))  # Diversidade de Entropia de Shannon
    # Inter-List Dissimilarity, nivel de features
    ##m_append(ILD(sis_recs, k, 0))  # Dissimilaridade dentro da lista por Cosseno
    ##m_append(ILD(sis_recs, k, 1))  # Dissimilaridade dentro da lista por Euclidiana
    # - não usar os dois acima, demorada muito para calcular
    m_append(ILD(sis_recs, k, 2))  # Dissimilaridade dentro da lista por Jaccard
    # m_append(ILD(sis_recs, k, 3))  # dissimilaridade dentro da lista por Manhathan
    # Extra-List Dissimilarity, nivel de itens
    m_append(ELD(sis_recs, k))  # Dissimilaridade entre lista, usa Jaccard

    # SORTE
    nov = Novidade(sis_recs, k)
    m_append(InespSerend(k, nov, apsi))  # Inesperado e Serendipidade
    # Para valores corretos de Inesperado e Serendipidade,
    # é necessário que a novidade e a apsi sejam calculadas depois

    # NOVIDADE
    m_append(nov)  # Novidade por itens lidos
    # Expected Profile Distance
    ##m_append(EPD(sis_recs, k, 0))  # EPD para perfil sobre 10 categorias
    ##m_append(EPD(sis_recs, k, 1))  # EPD para perfil sobre 30 categorias
    # Usar somente o EPD para 82 categorias, pois é o mais completo, ambos tem valores similares
    m_append(EPD(sis_recs, k, 2))  # EPD para perfil sobre 82 categorias
    # Self-Information Médio
    # m_append(SIM(sis_recs, k))  # Auto-Informação Média

    # PERSONALIZACAO
    m_append(apsi)  # Average Popularity Score Inversed
    m_append(Personalized(sis_recs, k))  # Personalized - Personalização por usuário

    print("\nMétricas de Avaliação Unitárias carregadas:")
    for i, m in enumerate(metricas):
        print(f"\t{i} {m.nome:<50}\t{m.tipo:46}\t{m.descricao}")
    return metricas


def get_metricas(params: Dict[str, Any], sis_recs: List[SistemaRecomendacao]):
    """Este método é responsável por carregar as métricas de avaliação

    Args:
        params (Dict[str, Any]): dicionário com os parâmetros do experimento
        sis_recs (List[SistemaRecomendacao]): lista de sistemas de recomendação

    Returns:
        list[MetricaAvaliacao]: métricas de avaliação
    """
    metricas: List[MetricaAvaliacao] = []
    m_append = metricas.append

    print("\nMétricas de Avaliação carregadas:")
    if "MA_ACESSOS" in params["metricas"]:
        m_append(MAAcessos(sis_recs))
        print("\tMA_ACESSOS")

    if "MA_SESSOES" in params["metricas"]:
        m_append(MASessoes(sis_recs))
        print("\tMA_SESSOES")

    # este deveria ser a primeira verificação, pois adiciona novos sistemas de recomendacao
    # mas como esse sistemas serão desconsiderados na avaliação, não há problema
    if "MA_MEMORIA" in params["metricas"]:
        lim_pop_rec = N_ITENS_POP_REC // 2
        sr_pop = procura_sis_rec_pelo_alias(sis_recs, ALIAS_POP_SEREND)
        if sr_pop is None:
            sr_pop = SRPopularidade(
                alias=ALIAS_POP_SEREND, n_recs=N_ITENS_POP_REC, n_tops=N_ITENS_POP_REC
            )
            sis_recs.append(sr_pop)

        sr_recenc = procura_sis_rec_pelo_alias(sis_recs, ALIAS_REC_SEREND)
        if sr_recenc is None:
            sr_recenc = SRRecencia(
                alias=ALIAS_REC_SEREND,
                n_recs=N_ITENS_POP_REC,
                n_tops=N_ITENS_POP_REC,
                lim_rec=SEGUNDOS_UMA_HORA,
            )
            sis_recs.append(sr_recenc)

        if isinstance(sr_pop, SRPopularidade) and isinstance(sr_recenc, SRRecencia):
            m_append(MAMemoria(sis_recs, sr_pop, sr_recenc, lim_pop_rec))
            print("\tMA_MEMORIA")
        else:
            print(
                "[ERRO in get_metricas]: não foi possivel adicionar a métrica de "
                "memória pois um dos srs necessários não foi configurado corretamente:"
                f"sr_pop @ {type(sr_pop)} sr_recenc @ {type(sr_recenc)}"
            )
            sys.exit()

    if "MA_CLASSES" in params["metricas"]:
        m_append(MAClasses(sis_recs))
        print("\tMA_CLASSES")

    return metricas


def procura_sis_rec_pelo_nome(
    l_sis_recs: List[SistemaRecomendacao], nome_sis: str
) -> Union[SistemaRecomendacao, None]:
    """
    Este método procura um sistema de recomendação na lista de sistemas, é esperado
    um nome de classe do sistema.

    Args:
        l_sis_recs (List[SistemaRecomendacao]): lista de sistemas de recomendação,
        nome_sis (str): nome da classe do sistema de recomendação
    """
    return next(filter(lambda sr: sr.nome == nome_sis, l_sis_recs), None)


def procura_sis_rec_pelo_alias(
    l_sis_recs: List[SistemaRecomendacao], alias_sis: str
) -> Union[SistemaRecomendacao, None]:
    """
    Este método procura um sistema de recomendação na lista de sistemas, é esperado
    um alias para procurar pelo sistema.

    Args:
        l_sis_recs (List[SistemaRecomendacao]): lista de sistemas de recomendação
        alias_sis (str): alias do sistema de recomendação
    """
    return next(filter(lambda sr: sr.alias == alias_sis, l_sis_recs), None)


def parsear_acessos(linha: str, itens: CatalogoItens) -> Tuple[Acesso, ContextoUsuario]:
    """
    Este método trata as linhas do arquivo de entrada de acessos.

    Args:
        linha (str): A linha a ser tratada.
        itens (CatalogoItens): Objeto de catálogo de itens.

    Returns:
        Tuple[Acesso, ContextoUsuario]: Acesso corrente e contexto do usuário.
    """
    valores = linha.rstrip("\n").split(
        ";"
    )  # Remove quebra de linha e separa os valores
    return gerar_acesso_ctxto_u(valores, itens)


def gerar_acesso_ctxto_u(
    valores: List[str], itens: CatalogoItens
) -> Tuple[Acesso, ContextoUsuario]:
    """
    Extrai os dados da linha processada e retorna os objetos estruturados.

    Args:
        valores (List[str]): Lista de valores extraídos da linha.
        itens (CatalogoItens): Objeto de catálogo de itens.

    Returns:
        Tuple[Acesso, ContextoUsuario]: Acesso e contexto do usuário.
    """
    time_stamp, user_id, item_id = map(int, valores[:3])
    categoria = itens.get_categoria(item_id)

    n_acesso, qtd_acessos = map(int, valores[3].split("/"))
    n_sessao, qtd_sessoes = map(int, valores[4].split("/"))

    next_ts = int(valores[5]) if valores[5] else None
    next_item_id = int(valores[6]) if valores[6] else None

    return Acesso(time_stamp, user_id, item_id, categoria), ContextoUsuario(
        n_acesso, qtd_acessos, n_sessao, qtd_sessoes, next_item_id, next_ts
    )


def get_fluxo_acessos(
    nome_arquivo_acessos: str, itens: CatalogoItens, filtro: FiltroAcessos
) -> Generator[Tuple[Acesso, ContextoUsuario], None, None]:
    """
    Este método é responsável por gerar o fluxo de acessos a partir do arquivo de entrada.

    Args:
        nome_arquivo_acessos (str): nome do arquivo de acessos
        itens (CatalogoItens): objeto de catalogo de itens
        filtro (FiltroAcessos): objeto de filtro de acessos

    Yields:
        Generator[Tuple[Acesso, ContextoUsuario], None, None]: tupla com o acesso corrente e
            o contexto do usuário
    """
    with open(nome_arquivo_acessos, "r", encoding="utf-8") as file_object_in:
        file_object_in.readline()  # cabeçalho
        while 1:
            linha = file_object_in.readline()
            if not linha:
                break
            acesso, ctxto_u = parsear_acessos(linha, itens)
            if not filtro.acesso_valido(acesso, ctxto_u):
                continue
            yield acesso, ctxto_u


def print_max_itens_carregados(
    itens: CatalogoItens, n_acessos: int, ultimo_ts: int, modo: str
):
    """
    Imprime o número de itens carregados e o tempo máximo carregado.

    Args:
        itens (Itens): objeto catálogo de itens
        n_acessos (int): número de acessos
        ultimo_ts (int): timestamp do último acesso
        modo (str): modo de execução
    """
    max_ts = itens.max_ts_carregado
    print(
        f"\tForam lidos {sftp(n_acessos)} acessos de {modo.lower()}"
        f" até o momento: ({data(ultimo_ts)} {hora(ultimo_ts)})\n"
        f"\tForam carregados {sftp(itens.get_num_itens())} itens,"
        f" tempo máximo: ({data(max_ts)} {hora(max_ts)})"
    )
