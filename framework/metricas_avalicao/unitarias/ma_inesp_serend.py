#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação de sorte Inesperado e
sua derivada Serendipidade."""

from collections import defaultdict
from array import array
from typing import Dict, List
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_uteis import div_safe
from metricas_avalicao.unitarias.ma_apsi import APSi
from metricas_avalicao.unitarias.ma_intermediaria import MAIntermediaria
from metricas_avalicao.unitarias.ma_novidade import Novidade
from sistemas_de_recomendacao.sistema_recomendacao import (
    SistemaRecomendacao,
    iterator_chaves,
)


class InespSerend(MAIntermediaria):
    """Classe que define a métrica de Inesperado e a sua derivada Serendipidade.
    A métrica Inesperado avalia a proporção de itens inesperados na lista de recomendação.
    A métrica Serendipidade avalia a sorte de um item inesperado recomendado ser lido.

    Itens inesperados são aqueles que não foram lidos pelo usuário
    e não estão entre os mais populares, itens novos não-popular.
    """

    def __init__(
        self,
        k_max: int,
        novidade: Novidade,
        apsi: APSi,
    ) -> None:
        """Método construtor das métricas Inesperado e Serendipidade.

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas;
            Novidade (Novidade): métrica de novidade;
            APSi (APSi): métrica de Average Popularity Score Inverted.
        """

        self.k_max = k_max
        self.novidade = novidade
        self.apsi = apsi

        # Inicializa os dicionários usando defaultdict e array para eficiência de memória
        self.n_recs_avaliados: Dict[int, array] = defaultdict(
            self.default_list_int_zeros
        )
        self.soma_inesperado: Dict[int, array] = defaultdict(
            self.default_list_float_zeros
        )
        self.soma_serendipidade: Dict[int, array] = defaultdict(
            self.default_list_float_zeros
        )

        super().__init__(
            "I+S: Inesperado e Serendipidade",
            "Sorte",
            "Proporção de inesperados nas recomendações e quantas vezes foram lidos",
            k_max,
        )

    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        itens_lidos = set(self.novidade.itens_lidos_u.get(acesso.id_usuario, []))

        f_itens_pop = self.apsi.sr_pop.item_e_popular
        proxima_leitura = ctxto_u.prox_item_id

        inesp = self.soma_inesperado[chave_sr]
        serend = self.soma_serendipidade[chave_sr]
        n_recs_avaliados = self.n_recs_avaliados[chave_sr]

        n_inesperados = 0
        sorte = 0

        for k, rec_id in enumerate(l_recs):
            if rec_id not in itens_lidos and not f_itens_pop(rec_id):
                n_inesperados += 1
                if rec_id == proxima_leitura:
                    sorte = 1

            inesp[k] += n_inesperados / (k + 1)
            serend[k] += sorte
            n_recs_avaliados[k] += 1

        # Para índices além do tamanho de l_recs, propaga os últimos valores calculados
        kmax = self.k_max
        n_recs = len(l_recs)
        if n_recs < kmax:
            inesp_v = div_safe(n_inesperados, n_recs)
            for k in range(n_recs, kmax):
                inesp[k] += inesp_v
                serend[k] += sorte
                n_recs_avaliados[k] += 1

    def final_sessao(
        self,
        sis_recs: List[SistemaRecomendacao],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        return

    def avaliar(
        self, sis_recs: List[SistemaRecomendacao], ctxto_teste: ContextoTeste
    ) -> None:
        for chave_sr in iterator_chaves(sis_recs):
            n_recs_avaliados = self.n_recs_avaliados[chave_sr]
            inesp = self.soma_inesperado[chave_sr]
            serend = self.soma_serendipidade[chave_sr]
            for k, n_avaliados in enumerate(n_recs_avaliados):
                if n_avaliados > 0:
                    inesp[k] = inesp[k] / n_avaliados
                    serend[k] = serend[k] / n_avaliados
                else:
                    inesp[k] = -1
                    serend[k] = -1

    def resetar(self):
        kmax = self.k_max
        for chave in list(self.soma_inesperado.keys()):
            self.soma_inesperado[chave] = array("f", [0.0] * kmax)
            self.soma_serendipidade[chave] = array("f", [0.0] * kmax)
            self.n_recs_avaliados[chave] = array("I", [0] * kmax)

    def get_cabecalho(self) -> str:
        kmax = self.k_max
        return (
            ";".join(f"Inesp@{k+1}" for k in range(kmax))
            + ";"
            + ";".join(f"Serend@{k+1}" for k in range(kmax))
        )

    def get_resultados(self, chave_sr: int) -> str:
        inesperado = self.soma_inesperado[chave_sr]
        serendipidade = self.soma_serendipidade[chave_sr]
        return (
            ";".join(f"{v:.5f}" if v >= 0 else "" for v in inesperado)
            + ";"
            + ";".join(f"{v:.5f}" if v >= 0 else "" for v in serendipidade)
        )
