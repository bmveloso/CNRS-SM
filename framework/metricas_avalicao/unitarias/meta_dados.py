#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a class de objetos Meta Dados."""

from typing import List, Set
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import SEGUNDOS_UM_DIA, SEGUNDOS_UMA_HORA, TS_MAX
from metricas_avalicao.unitarias.ma_apsi import APSi
from metricas_avalicao.unitarias.ma_intermediaria import MAIntermediaria
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class MD(MAIntermediaria):
    """Classe que define a métrica que captura metadados dos dados por fold."""

    def __init__(self, apsi: APSi) -> None:
        """Método construtor da métrica de metadados:
        - NL Número de Listas de recomendação (no fold);
        - NUN Número de Usuários Novos (no fold);
        - NTU Número Total de Usuários únicos;
        - NIN Número de Itens Novos (no fold);
        - NIR Número de Itens Relevantes (no fold);
        - NTI Número Total de Itens únicos;
        - STL Soma dos Tempos de Leitura;
        - NTA Número Total de Acessos;
        - NTS Número Total de Sessões;
        - NSNF Número de Sessões Não Finalizadas;
        - Pop10k Número de acessos a itens populares (top 10k) (no fold);
        - Pop1k Número de acessos a itens populares (top 1k) (no fold);
        - Pop100 Número de acessos a itens populares (top 100) (no fold);
        - Rec1D Número de acessos a itens recentes (1 dia) (no fold);
        - Rec12H Número de acessos a itens recentes (12 horas) (no fold);
        - Rec3H Número de acessos a itens recentes (3 horas) (no fold).
        """

        self.num_listas: int = 0
        self.total_users: int = 0
        self.num_users_novos: int = 0
        self.total_itens: int = 0
        self.num_itens_novos: int = 0
        self.num_itens_rel: int = 0
        self.total_acessos: int = 0
        self.total_sessoes: int = 0
        self.soma_tempo_leitura: int = 0

        self.ts_min = TS_MAX
        self.ts_max = 0

        self.set_users: Set[int] = set()
        self.users_sessao_ativa: Set[int] = set()
        self.dic_itens_rel: Set[int] = set()

        # soma dos acessos a itens populares
        self.apsi = apsi
        self.soma_pop: List[int] = [0, 0, 0]
        self.top_k: List[int] = [10_000, 1_000, 100]
        # soma dos acessos a itens recentes
        self.soma_rec: List[int] = [0, 0, 0]
        self.lim_rec: List[int] = [
            SEGUNDOS_UM_DIA,
            12 * SEGUNDOS_UMA_HORA,
            3 * SEGUNDOS_UMA_HORA,
        ]
        super().__init__("Metadados", "informações", "Metadados", 0)

    def contabilizar(
        self,
        chave_sr: int,
        l_recs: List[int],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        if chave_sr > 0:
            return

        self.total_acessos += 1
        id_usuario = acesso.id_usuario
        if id_usuario not in self.set_users:
            self.set_users.add(id_usuario)
        # o usuário é novo se for a primeira vez que ele acessa
        if ctxto_u.n_acesso == 1:
            self.num_users_novos += 1
        self.users_sessao_ativa.add(id_usuario)
        self.dic_itens_rel.add(acesso.id_item)

        ts_atual = acesso.ts_corrente
        self.ts_min = min(self.ts_min, ts_atual)
        self.ts_max = max(self.ts_max, ts_atual)

        prox_item_id, ts_prox_leitura = ctxto_u.prox_item_id, ctxto_u.prox_ts
        if prox_item_id is None or ts_prox_leitura is None:
            return
        self.num_listas += 1

        for k, pop_k in enumerate(self.top_k):
            if self.apsi.sr_pop.item_e_popular(prox_item_id, pop_k):
                self.soma_pop[k] += 1
        self.soma_tempo_leitura += ts_prox_leitura - ts_atual

        ts_criacao = ContextoTeste.get_instance().itens.get_ts_criacao(prox_item_id)
        delta = ts_prox_leitura - ts_criacao
        for i, lim_rec in enumerate(self.lim_rec):
            if delta <= lim_rec:
                self.soma_rec[i] += 1

    def final_sessao(
        self,
        sis_recs: List[SistemaRecomendacao],
        acesso: Acesso,
        ctxto_u: ContextoUsuario,
    ) -> None:
        self.users_sessao_ativa.discard(acesso.id_usuario)
        self.dic_itens_rel.add(acesso.id_item)
        self.total_sessoes += 1
        self.total_acessos += 1

    def avaliar(
        self, sis_recs: List[SistemaRecomendacao], ctxto_teste: ContextoTeste
    ) -> None:
        self.total_users = len(self.set_users)
        self.total_itens = len(ctxto_teste.itens.d_itens)
        self.num_itens_rel = len(self.dic_itens_rel)
        self.num_itens_novos = ctxto_teste.cont_itens_janela_tempo(
            self.ts_min, self.ts_max
        )

    def resetar(self):
        self.num_listas = 0
        self.num_users_novos = 0
        self.num_itens_novos = 0
        self.num_itens_rel = 0
        self.soma_tempo_leitura = 0

        self.ts_min = TS_MAX
        self.ts_max = 0
        self.dic_itens_rel.clear()
        self.soma_pop = [0, 0, 0]
        self.soma_rec = [0, 0, 0]

    def get_cabecalho(self) -> str:
        return "NL;NUN;NTU;NIN;NIR;NTI;STL;NTA;NTS;NSNF;Pop10k;Pop1k;Pop100;Rec1D;Rec12H;Rec3H"

    def get_resultados(self, chave_sr: int) -> str:
        return ";".join(
            map(
                str,
                [
                    self.num_listas,
                    self.num_users_novos,
                    self.total_users,
                    self.num_itens_novos,
                    self.num_itens_rel,
                    self.total_itens,
                    self.soma_tempo_leitura,
                    self.total_acessos,
                    self.total_sessoes,
                    len(self.users_sessao_ativa),
                    self.soma_pop[0],
                    self.soma_pop[1],
                    self.soma_pop[2],
                    self.soma_rec[0],
                    self.soma_rec[1],
                    self.soma_rec[2],
                ],
            )
        )
