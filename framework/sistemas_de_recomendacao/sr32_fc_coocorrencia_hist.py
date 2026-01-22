#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define as classes dos Sistemas de Recomendação baseado em coocorrencia."""

from typing import Dict, Generator, List, Optional
from heapq import nlargest
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA
from auxiliares.my_decorators import pre_processor_recs
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class SRCoocorrenciaAjustePeriodico(SistemaRecomendacao):
    """Sistema de recomendação baseado em coocorrência de itens com ajuste periódico"""

    def __init__(
        self,
        nome: str = "Filtragem Colaborativa;Modelo;Coocorrência;Ajuste Periódico",
        alias: Optional[str] = None,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
    ):
        """Esta classe define o sistema de recomendação baseado em coocorrencia de itens

        Args:
            nome (str, optional): nome do sistema.
                Defaults to "Filtragem Colaborativa;Modelo;Coocorrência;Sem Ajuste Temporal".
            alias (str): alias do sistema de recomendação para o teste;
            n_recs (int, optional): número de itens para recomendar.
                Defaults to N_REC_JOA.
            n_tops (int, optional): número de itens para manter na memória.
                Defaults to N_REC_JOA.
            rec_alvo (bool, optional): permitir recomendar o próprio item alvo.
                Defaults to False.
        """
        self.coocorrencia_temporaria: Dict[int, Dict[int, int]] = {}
        self.coocorrencia_ajustada: Dict[int, Dict[int, int]] = {}
        self.ultimo_item_por_usuario: Dict[int, int] = {}

        p_e = self.get_parametros_especificos()
        aleatorio = n_tops > n_recs
        if alias is None:
            alias = (
                f"32-COO_AP_NR{n_recs}_NT{n_tops}"
                f"{'_A' if aleatorio else ''}{'_RA' if rec_alvo else ''}"
            )
        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e)

    def get_parametros_especificos(self) -> str:
        """Este método retorna os parâmetros específicos do sistema de recomendação"""
        return ""

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        item_alvo = acesso.id_item
        usuario_alvo = acesso.id_usuario
        s_cooc_temp = self.coocorrencia_temporaria

        if item_alvo not in s_cooc_temp:
            s_cooc_temp[item_alvo] = {}

        s_ultimo_item_por_usuario = self.ultimo_item_por_usuario

        if usuario_alvo in s_ultimo_item_por_usuario:
            ultimo_item = s_ultimo_item_por_usuario[usuario_alvo]
            if item_alvo in s_cooc_temp[ultimo_item]:
                s_cooc_temp[ultimo_item][item_alvo] += 1
            else:
                s_cooc_temp[ultimo_item][item_alvo] = 1

        s_ultimo_item_por_usuario[usuario_alvo] = item_alvo

        if ctxto_u.prox_item_id is None:
            del s_ultimo_item_por_usuario[usuario_alvo]

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        self.coocorrencia_ajustada = {
            k: v.copy() for k, v in self.coocorrencia_temporaria.items()
        }

    @pre_processor_recs
    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        s_cooc_itens = self.coocorrencia_ajustada
        top_itens = []
        item_alvo = acesso.id_item

        if item_alvo not in s_cooc_itens:
            return []

        coocorencias = s_cooc_itens[item_alvo]

        def get_pesos(item: int) -> int:
            return coocorencias.get(item, 0)

        top_itens = nlargest(self.n_tops, coocorencias, key=get_pesos)

        s_n_recs = self.n_recs
        if self.aleatorio and len(top_itens) > s_n_recs:
            l_recs = self.escolha_aleatoria(top_itens, top_itens.index)
        else:
            l_recs = top_itens[:s_n_recs]

        return self.pos_proces_l_rec(item_alvo, l_recs)

    def start_recs(
        self, acesso: Acesso, ctxto_u: ContextoUsuario
    ) -> Generator[int, None, None]:
        s_cooc_itens = self.coocorrencia_ajustada
        item_alvo = acesso.id_item

        if item_alvo in s_cooc_itens:
            coocs = s_cooc_itens[item_alvo]
            yield from sorted(coocs, key=lambda x: coocs[x], reverse=True)
