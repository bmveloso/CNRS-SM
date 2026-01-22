#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação APSi: Average Popularity Score Inversed."""

from typing import List
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_uteis import div_safe
from metricas_avalicao.unitarias.ma_intermediaria import MAIntermediaria
from sistemas_de_recomendacao.sistema_recomendacao import (
    SistemaRecomendacao,
    iterator_chaves,
)
from sistemas_de_recomendacao.sr11_np_pop_reajuste_fixo import (
    SRPopularidadeReajusteFixo,
)


class APSi(MAIntermediaria):
    """Classe que define a métrica APSi, que avalia o valor inverso da médio de popularidade das
    lista de um sistema de recomendação."""

    def __init__(
        self, sis_recs: List[SistemaRecomendacao], k_max: int, n_tops: int = 10_000
    ) -> None:
        """Método construtor da métrica APSi - Average Popularity Score Inversed
        (Valor Médio de Popularidade Inversa).

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas;
            n_tops (int): número de itens populares a serem considerados
        """
        self.sr_pop = SRPopularidadeReajusteFixo(
            n_recs=n_tops, n_tops=n_tops, nr_ajuste=100
        )  # O n_recs deve ser igual ao n_tops para que SRPop não seja aleatório
        all_clicks = ContextoTeste.get_instance().itens.get_all_clicks()
        self.sr_pop.acumular_lista(all_clicks)
        chaves_srs = list(iterator_chaves(sis_recs))
        self.soma_aps = {chave: [0.0] * k_max for chave in chaves_srs}
        self.n_acessos_avaliados = {chave: [0] * k_max for chave in chaves_srs}
        self.apsi = {chave: [-1.0] * k_max for chave in chaves_srs}
        self.max_chave = max(chaves_srs)
        super().__init__(
            "APSi: Average Popularity Score Inversed",
            "Personalização por popularidade",
            "Inverso do Valor Médio de Popularidade",
            k_max,
        )

    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        soma_aps = self.soma_aps[chave_sr]
        n_acessos = self.n_acessos_avaliados[chave_sr]
        f_pop = self.sr_pop.score_pop_item
        pop_acu = 0.0

        for k, item in enumerate(l_recs):
            pop_acu += f_pop(item)
            soma_aps[k] += pop_acu / (k + 1)
            n_acessos[k] += 1

        kmax = self.k_max
        n_recs = len(l_recs)
        # Preencher valores faltantes (cold start)
        if n_recs < kmax:
            aps_medio = div_safe(pop_acu, n_recs)
            for k in range(n_recs, kmax):
                soma_aps[k] += aps_medio
                n_acessos[k] += 1

        # acumula somente no último SR avaliado
        if chave_sr == self.max_chave:
            self.sr_pop.acumular(acesso, ctxto_u)

    def final_sessao(
        self,
        sis_recs: List[SistemaRecomendacao],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        self.sr_pop.acumular(acesso, ctxto_u)

    def avaliar(
        self, sis_recs: List[SistemaRecomendacao], ctxto_teste: ContextoTeste
    ) -> None:
        for chave_sr in iterator_chaves(sis_recs):
            soma_aps = self.soma_aps[chave_sr]
            n_acessos = self.n_acessos_avaliados[chave_sr]
            apsi = self.apsi[chave_sr]
            num_recs = sis_recs[chave_sr].get_num_recs_avaliar()

            for k in range(num_recs):
                apsi[k] = 1.0 - div_safe(soma_aps[k], n_acessos[k])

        self.sr_pop.ajustar(None, None)  # type: ignore

    def resetar(self):
        for chave_sr in self.soma_aps:
            self.soma_aps[chave_sr] = [0.0 for _ in range(self.k_max)]
            self.n_acessos_avaliados[chave_sr] = [0 for _ in range(self.k_max)]
            self.apsi[chave_sr] = [-1 for _ in range(self.k_max)]

    def get_cabecalho(self) -> str:
        return ";".join(f"APSi@{k+1}" for k in range(self.k_max))

    def get_resultados(self, chave_sr: int) -> str:
        return ";".join(f"{v:.5f}" if v >= 0 else "" for v in self.apsi[chave_sr])
