#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Métrica de Avaliação de Acurácia FScore e seus componentes: Precisão e Revoão."""

from typing import Dict, List, Tuple, Set
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_uteis import div_safe
from metricas_avalicao.unitarias.ma_intermediaria import MAIntermediaria
from sistemas_de_recomendacao.sistema_recomendacao import (
    SistemaRecomendacao,
    iterator_chaves,
)


class FScore(MAIntermediaria):
    """Classe que define a métrica F-Score,
    que avalia a taxa de cliques de um sistema de recomendação por sessão."""

    def __init__(self, sis_recs: List[SistemaRecomendacao], k_max: int) -> None:
        """Método construtor da métrica FScore

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            k_max (int): número máximo de recomendações a serem avaliadas.
        """
        # chave do dicionário: (id_usuario, num_sessao)
        self.s_u_relev: Dict[Tuple[int, int], Set[int]] = {}
        self.s_u_recom: Dict[Tuple[int, int], Dict[int, List[List[int]]]] = {}
        self.n_sessoes_avaliadas: int = 0

        self.soma_precisao = {
            chave: [0.0] * k_max for chave in iterator_chaves(sis_recs)
        }
        self.soma_revocacao = {
            chave: [0.0] * k_max for chave in iterator_chaves(sis_recs)
        }
        self.soma_fscore = {chave: [0.0] * k_max for chave in iterator_chaves(sis_recs)}

        super().__init__(
            "P, R e F-Score",
            "Acurácia de predição por sessão",
            "F-Score médio por sessões, mais seus componentes: Precisão e Revocação",
            k_max,
        )

    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        chave_u_s = (acesso.id_usuario, ctxto_u.n_sessao)

        if ctxto_u.prox_item_id is None:
            return

        self.s_u_relev.setdefault(chave_u_s, set()).add(ctxto_u.prox_item_id)
        self.s_u_recom.setdefault(chave_u_s, {}).setdefault(chave_sr, []).append(l_recs)

    def calcular_prf(
        self, sis_recs: List[SistemaRecomendacao], chave_u_s: Tuple[int, int]
    ) -> None:
        """
        Este método calcula a precisão, revocação e F-Score para uma sessão de um usuário, além de
        contabilizar o numero de sessões avaliadas e limpar a memória.

        Args:
            sis_recs (List[SistemaRecomendacao]): lista dos sistemas de recomendação;
            chave_u_s (Tuple[int, int]): chave do dicionário de sessões (id_usuario, n_sessao).
        """
        set_lidos = self.s_u_relev[chave_u_s]
        num_recup = len(set_lidos)
        s_u_recom = self.s_u_recom[chave_u_s]

        for chave in iterator_chaves(sis_recs):
            soma_precisao = self.soma_precisao[chave]
            soma_revocacao = self.soma_revocacao[chave]
            soma_fscore = self.soma_fscore[chave]
            set_recs = set()

            num_recs_avaliar = sis_recs[chave].get_num_recs_avaliar()
            for k in range(num_recs_avaliar):
                # Criar o conjunto de recomendações de forma eficiente
                set_recs = {recs[k] for recs in s_u_recom[chave] if len(recs) > k}

                # Uso de '&' para interseção rápida
                num_acertos = len(set_lidos & set_recs)
                num_recom = len(set_recs)

                p = div_safe(num_acertos, num_recom)  # Precisão
                r = div_safe(num_acertos, num_recup)  # Revocação
                a_2 = (k + 1) ** 2
                fscore = div_safe((a_2 + 1) * p * r, a_2 * p + r)

                soma_precisao[k] += p
                soma_revocacao[k] += r
                soma_fscore[k] += fscore

        self.n_sessoes_avaliadas += 1
        # Limpando a memória
        del self.s_u_relev[chave_u_s]
        del self.s_u_recom[chave_u_s]

    def final_sessao(
        self,
        sis_recs: List[SistemaRecomendacao],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        chave_u_s = (acesso.id_usuario, ctxto_u.n_sessao)
        # caso seja uma sessão-una, não vai ter chave de usuário e sessão na memória
        if chave_u_s not in self.s_u_relev:
            return
        self.calcular_prf(sis_recs, chave_u_s)

    def avaliar(
        self, sis_recs: List[SistemaRecomendacao], ctxto_teste: ContextoTeste
    ) -> None:
        # Finalizando as sessões que não foram finalizadas, para calcular as métricas
        for chave_u_s in list(self.s_u_relev.keys()):
            self.calcular_prf(sis_recs, chave_u_s)
        # Calculando a média das métricas
        n_sessoes = self.n_sessoes_avaliadas
        kmax = self.k_max

        for chave_sr in iterator_chaves(sis_recs):
            nRec = sis_recs[chave_sr].get_num_recs_avaliar()
            soma_precisao = self.soma_precisao[chave_sr]
            soma_revocacao = self.soma_revocacao[chave_sr]
            soma_fscore = self.soma_fscore[chave_sr]
            for k in range(kmax):
                if k < nRec:
                    soma_precisao[k] /= n_sessoes
                    soma_revocacao[k] /= n_sessoes
                    soma_fscore[k] /= n_sessoes
                else:
                    soma_precisao[k] = -1.0
                    soma_revocacao[k] = -1.0
                    soma_fscore[k] = -1.0

    def resetar(self):
        self.s_u_relev.clear()
        self.s_u_recom.clear()
        kmax = self.k_max
        for chave in self.soma_precisao:
            self.soma_precisao[chave][:] = [0.0] * kmax
            self.soma_revocacao[chave][:] = [0.0] * kmax
            self.soma_fscore[chave][:] = [0.0] * kmax

        self.n_sessoes_avaliadas = 0

    def get_cabecalho(self) -> str:
        return (
            ";".join(f"P@{k+1}" for k in range(self.k_max))
            + ";"
            + ";".join(f"R@{k+1}" for k in range(self.k_max))
            + ";"
            + ";".join(f"F{k+1}" for k in range(self.k_max))
        )

    def get_resultados(self, chave_sr: int) -> str:
        precisao = self.soma_precisao[chave_sr]
        revocacao = self.soma_revocacao[chave_sr]
        fscore = self.soma_fscore[chave_sr]
        return (
            ";".join(f"{v:.5f}" if v >= 0 else "" for v in precisao)
            + ";"
            + ";".join(f"{v:.5f}" if v >= 0 else "" for v in revocacao)
            + ";"
            + ";".join(f"{v:.5f}" if v >= 0 else "" for v in fscore)
        )
