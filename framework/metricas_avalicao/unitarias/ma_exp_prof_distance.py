#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação de Novidade EPD: Expected Profile Distance."""

from math import sqrt
from typing import Dict, List
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import (
    N_CATEG_AJUSTADAS,
    N_CATEG_ORIGINAIS,
    N_CATEG_SEMI_AJUS,
)
from auxiliares.funcoes_uteis import div_safe
from metricas_avalicao.unitarias.ma_intermediaria import MAIntermediaria
from sistemas_de_recomendacao.sistema_recomendacao import (
    SistemaRecomendacao,
    iterator_chaves,
)


class EPD(MAIntermediaria):
    """Classe que define a métrica EPD Expected Profile Distance (EPD) - distância do perfil esperado.
    A métrica EPD avalia a distância entre o perfil de usuário esperado e o perfil de usuário real.
    Os perfis são criado pela contagem de itens por categoria.
    """

    def __init__(
        self, sis_recs: List[SistemaRecomendacao], k_max: int, modo: int
    ) -> None:
        """Método construtor da métrica EPD distância do perfil esperado.
        O cálculo da Expected Profile Distance (EPD) calcula a raiz quadrada da soma das diferenças
        ao quadrado entre os valores recuperados e relevantes para cada categoria em um vetor de
        tamanho n. Essa fórmula equivale a uma distância Euclidiana no espaço multidimensional.

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas.
            modo (int): nivel da categoria de itens a ser considerado:
                0 - Categoria de itens de primeiro nível (10);
                1 - Categoria de itens de segundo nível (30);
                2 - Categoria de itens de terceiro nível (82);
        """
        self.modo: int = modo
        self.n_categs = [N_CATEG_AJUSTADAS, N_CATEG_SEMI_AJUS, N_CATEG_ORIGINAIS][modo]

        self.cont_rel = [0] * self.n_categs
        chaves_srs = list(iterator_chaves(sis_recs))
        self.cont_rec = {
            chave_sr: [[0] * self.n_categs for _ in range(k_max)]
            for chave_sr in chaves_srs
        }
        self.epd = {chave_sr: [-1.0] * k_max for chave_sr in chaves_srs}
        self.get_categoria_nivel = (
            ContextoTeste.get_instance().itens.get_categoria_nivel
        )

        super().__init__(
            f"EPD{self.n_categs}c: Expected Profile Distance by {self.n_categs} categories",
            "Novidade por divergência de perfil",
            f"Distância das recomendações com o perfil-esperado nas {self.n_categs} categorias",
            k_max,
        )

    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        cont_rec = self.cont_rec[chave_sr]
        get_categoria_nivel = self.get_categoria_nivel
        modo = self.modo
        kmax = self.k_max

        for i, item in enumerate(l_recs):
            cat = get_categoria_nivel(item, modo)
            # contabilizar da posição atual até o k maximo
            for k in range(i, kmax):
                cont_rec[k][cat] += 1

        self.cont_rel[get_categoria_nivel(acesso.id_item, modo)] += 1

    def final_sessao(
        self,
        sis_recs: List[SistemaRecomendacao],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        self.cont_rel[self.get_categoria_nivel(acesso.id_item, self.modo)] += 1

    def avaliar(
        self, sis_recs: List[SistemaRecomendacao], ctxto_teste: ContextoTeste
    ) -> None:

        n_rel = sum(self.cont_rel)
        if n_rel == 0:
            return
        n_categs = self.n_categs

        perf_rel = [div_safe(self.cont_rel[c], n_rel) for c in range(n_categs)]
        # norma = sqrt(n_categs)

        for chave in iterator_chaves(sis_recs):
            recup_sr = self.cont_rec[chave]
            epd = self.epd[chave]

            for k in range(self.k_max):
                num_rec = sum(recup_sr[k])
                if num_rec == 0:
                    epd[k] = -1.0
                    continue

                perf_rec = [div_safe(recup_sr[k][c], num_rec) for c in range(n_categs)]
                epd[k] = (
                    sqrt(sum((perf_rec[c] - perf_rel[c]) ** 2 for c in range(n_categs)))
                    # / norma
                )

    def resetar(self):
        self.cont_rel = [0] * self.n_categs
        for chave_sr in self.cont_rec:
            self.cont_rec[chave_sr] = [[0] * self.n_categs for _ in range(self.k_max)]
            self.epd[chave_sr] = [-1.0] * self.k_max

    def get_cabecalho(self) -> str:
        return ";".join(f"EPD{self.n_categs}c@{k+1}" for k in range(self.k_max))

    def get_resultados(self, chave_sr: int) -> str:
        return ";".join(f"{v:.5f}" if v >= 0 else "" for v in self.epd[chave_sr])
