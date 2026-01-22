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


class SRCoocorrencia(SistemaRecomendacao):
    """Sistema de recomendação baseado em coocorrencia de itens sem ajuste temporal"""

    def __init__(
        self,
        nome: str = "Filtragem Colaborativa;Modelo;Coocorrência;Ajuste Instantâneo",
        alias: Optional[str] = None,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False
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
        self.coocorrencia_itens: Dict[int, Dict[int, int]] = {}
        self.ultimo_item_por_usuario: Dict[int, int] = {}
        p_e = self.get_parametros_especificos()
        aleatorio = n_tops > n_recs
        if alias is None:
            alias = (
                f"30-COO_NR{n_recs}_NT{n_tops}"
                f"{'_A' if aleatorio else ''}{'_RA' if rec_alvo else ''}"
            )
        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e)

    def get_parametros_especificos(self) -> str:
        """Este método retorna os parâmetros específicos do sistema de recomendação"""
        return ""

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        item_alvo = acesso.id_item
        usuario_alvo = acesso.id_usuario
        s_cooc_itens = self.coocorrencia_itens
        if item_alvo not in s_cooc_itens:
            s_cooc_itens[item_alvo] = {}
        s_ultimo_item_por_usuario = self.ultimo_item_por_usuario

        # contabilizando as coocorrencias
        if usuario_alvo in s_ultimo_item_por_usuario:
            ultimo_item = s_ultimo_item_por_usuario[usuario_alvo]
            if item_alvo in s_cooc_itens[ultimo_item]:
                s_cooc_itens[ultimo_item][item_alvo] += 1
            else:
                s_cooc_itens[ultimo_item][item_alvo] = 1
        s_ultimo_item_por_usuario[usuario_alvo] = item_alvo

        # se não houver proxima leitura vamos excluir da memoria a informação do acesso atual
        if ctxto_u.prox_item_id is None:
            del s_ultimo_item_por_usuario[usuario_alvo]

        # print("[RECSYS-%s]\tAcumulado o acesso ao item_alvo: %s feito pelo usuario_alvo: %s,
        # no instante: %s" %(self.nome, item_alvo, usuario_alvo, tempo_corrente))

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        return

    @pre_processor_recs
    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        s_cooc_itens = self.coocorrencia_itens
        # parte da recomendação de coocorrencia
        top_itens = []
        item_alvo = acesso.id_item
        if item_alvo in s_cooc_itens:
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

    def start_recs(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> Generator[int, None, None]:
        s_cooc_itens = self.coocorrencia_itens
        item_alvo = acesso.id_item
        if item_alvo in s_cooc_itens:
            coocs = s_cooc_itens[item_alvo]

            for item in sorted(coocs, key=lambda x: coocs[x], reverse=True):
                yield item
