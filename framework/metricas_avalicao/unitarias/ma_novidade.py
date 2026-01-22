#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação Novidade."""

from typing import Dict, List, Set
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_uteis import div_safe
from metricas_avalicao.unitarias.ma_intermediaria import MAIntermediaria
from sistemas_de_recomendacao.sistema_recomendacao import (
    SistemaRecomendacao,
    iterator_chaves,
)


class Novidade(MAIntermediaria):
    """Classe que define a métrica Novidade pelos itens lidos/não lidos."""

    def __init__(self, sis_recs: List[SistemaRecomendacao], k_max: int) -> None:
        """Método construtor da métrica Novidade

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas.
        """
        self.itens_lidos_u: Dict[int, Set[int]] = {}
        chaves_srs = list(iterator_chaves(sis_recs))
        self.soma_nov = {chave: [0.0] * k_max for chave in chaves_srs}
        self.n_acessos_avaliados = {chave: [0] * k_max for chave in chaves_srs}
        self.max_chave = max(chaves_srs)

        super().__init__(
            "Nov: Novelty", "Novidade", "Novidade por itens lidos/não lidos", k_max
        )

    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        chave_u = acesso.id_usuario
        soma_novidade = self.soma_nov[chave_sr]
        n_acessos_avaliados = self.n_acessos_avaliados[chave_sr]

        # Inicializando set de itens lidos para o usuário, se necessário
        if chave_u not in self.itens_lidos_u:
            self.itens_lidos_u[chave_u] = set()
        itens_lidos = self.itens_lidos_u[chave_u]
        n_novos = 0
        n_recs = len(l_recs)
        kmax = self.k_max

        # Contabilizando a novidade
        for k in range(n_recs):
            if l_recs[k] not in itens_lidos:
                n_novos += 1
            soma_novidade[k] += n_novos / (k + 1)
            n_acessos_avaliados[k] += 1

        # Preenchendo os valores restantes, se cold start
        if n_recs < kmax:
            for k in range(n_recs, kmax):
                soma_novidade[k] += n_novos / (k + 1)
                n_acessos_avaliados[k] += 1

        # Atualizando os itens lidos pelo usuário, somente na última avaliação
        if chave_sr == self.max_chave:
            itens_lidos.add(acesso.id_item)

    def final_sessao(
        self,
        sis_recs: List[SistemaRecomendacao],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        chave_u = acesso.id_usuario
        if chave_u not in self.itens_lidos_u:
            self.itens_lidos_u[chave_u] = set()
        self.itens_lidos_u[chave_u].add(acesso.id_item)

    def avaliar(
        self, sis_recs: List[SistemaRecomendacao], ctxto_teste: ContextoTeste
    ) -> None:
        kmax = self.k_max
        for chave_sr in iterator_chaves(sis_recs):
            n_acessos = self.n_acessos_avaliados[chave_sr]
            soma_novidade = self.soma_nov[chave_sr]
            for k in range(kmax):
                if n_acessos[k] > 0:
                    soma_novidade[k] /= n_acessos[k]
                else:
                    soma_novidade[k] = -1

    def resetar(self):
        self.itens_lidos_u = {}
        for chave in self.soma_nov:
            self.soma_nov[chave] = [0.0] * self.k_max
            self.n_acessos_avaliados[chave] = [0] * self.k_max

    def get_cabecalho(self) -> str:
        return ";".join(f"Nov@{k+1}" for k in range(self.k_max))

    def get_resultados(self, chave_sr: int) -> str:
        return ";".join(f"{v:.5f}" if v >= 0 else "" for v in self.soma_nov[chave_sr])
