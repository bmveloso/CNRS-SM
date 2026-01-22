"""Arquivo com principais constantes do projeto de recomendação."""

# esse valor pode ser melhor calibrado com mais dados,
NUM_ITENS_CARREGAR_RODADA = 1_000
# por hora os resultados são pouco conclusivos no número de itens para carregar
# por chunck de memória, avaliar com mais dados depois.

# numero de itens que vamos considerar no top-k populares e top-k recentes, valor do k.
N_ITENS_POP_REC = 1000
N_REC_JOA = 4

# Sobre quantidade de segundos em outros unidades
SEGUNDOS_UMA_HORA = 3600
SEGUNDOS_UM_DIA = 86400
SEGUNDOS_UMA_SEMANA = 604800
QUANTIDADE_DIAS_MES = 28
SEGUNDOS_UM_MES = 2419200

TS_MAX = 10368000  # Considerando 120 dias

# sobre os modos de operação do teste:

MODO_TREINO = "TREINO"
MODO_TESTE = "TESTE"
MODO_VALIDACAO = "VALIDACAO"

N_CATEG_ORIGINAIS = 82
N_CATEG_SEMI_AJUS = 30
N_CATEG_AJUSTADAS = 10

ALIAS_REC_SEREND = "*Rec-Serend"
ALIAS_POP_SEREND = "*Pop-Serend"

PRINTS_LINHA = 1_000


def recencia_to_str(recencia: int) -> str:
    """Retorna uma string com a recência em dias ou horas."""
    if recencia < SEGUNDOS_UM_DIA:
        n_horas = recencia // SEGUNDOS_UMA_HORA
        return f"00D{n_horas:02}H"
    # else
    n_dias = recencia // SEGUNDOS_UM_DIA
    return f"{n_dias:02}D00H"
