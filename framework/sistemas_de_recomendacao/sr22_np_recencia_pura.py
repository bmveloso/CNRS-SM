#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos recomendadores não-personalizados baseados em Recência"""

from typing import Tuple, List, Optional
import bisect
import copy
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA
from auxiliares.my_decorators import pre_processor_recs
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class SRRecenciaPura(SistemaRecomendacao):
    """Sistema de Recomendação não personalizado de Recência dos itens"""

    def __init__(
        self,
        nome: str = "Não Personalizado;Recência Pura;Ajuste Temporal;",
        alias: Optional[str] = None,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
    ) -> None:
        """Esta classe define o sistema de recomendação não personalizado de Recência dos itens

        Args:
            nome (str, optional): nome do sitema;
                Defaults to "Não Personalizado;Recência Pura;Com Ajuste Temporal;".
            alias (str): alias do sistema de recomendação para o teste;
            n_recs (int, optional): Número de itens para recomendar.
                Defaults to N_REC_JOA;
            n_tops (int, optional): Número de itens para manter na memória.
                Defaults to N_REC_JOA;
            rec_alvo (bool, optional): Permitir recomendar o próprio item alvo.
                Defaults to False.
        """
        # lista de (ts, item_id), ordenada por ts
        self.itens_recentes: List[Tuple[int, int]] = []
        self.top_recentes: List[int] = []

        # Referencia a função do contexto do teste
        self.get_ts_criacao = ContextoTeste.get_instance().itens.get_ts_criacao

        p_e = self.get_parametros_especificos()
        aleatorio = n_tops > n_recs
        if alias is None:
            alias = (
                f"22-REC_PURA_NR{n_recs}_NT{n_tops}"
                f"{'_A' if aleatorio else ''}{'_RA' if rec_alvo else ''}"
            )
        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e)

    def __deepcopy__(self, memo):
        cls = self.__class__
        result = cls.__new__(cls)
        memo[id(self)] = result

        for k, v in self.__dict__.items():
            if k == "get_ts_criacao":
                setattr(result, k, v)  # ou None, se preferir resetar
            else:
                setattr(result, k, copy.deepcopy(v, memo))
        return result

    def get_parametros_especificos(self) -> str:
        """Este método retorna os parâmetros específicos do sistema de recomendação"""
        return ""

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        item_id = acesso.id_item
        ts = self.get_ts_criacao(item_id)

        pos = bisect.bisect_left(self.itens_recentes, (-ts, item_id))
        if pos < self.n_recs:
            bisect.insort_left(self.itens_recentes, (-ts, item_id))
            if len(self.itens_recentes) > self.n_recs:
                self.itens_recentes.pop()

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        self.top_recentes = [
            item_id for _, item_id in self.itens_recentes[: self.n_tops]
        ]

    @pre_processor_recs
    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        item_alvo = acesso.id_item
        s_n_recs = self.n_recs
        top_itens = self.top_recentes
        if self.aleatorio and len(top_itens) > s_n_recs:
            l_recs = self.escolha_aleatoria(top_itens, None)
        else:
            l_recs = top_itens[:s_n_recs]

        return self.pos_proces_l_rec(item_alvo, l_recs)
