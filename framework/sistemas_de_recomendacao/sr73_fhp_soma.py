#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Sistemas de Recomendação de Filtragem Híbrida Paralela 
baseado em hibridização das recomendações por soma ponderadas."""
from typing import Dict, List, Optional
from heapq import nlargest
from math import sqrt
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.constantes import N_REC_JOA
from auxiliares.contexto_usuario import ContextoUsuario
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao
from sistemas_de_recomendacao.sr70_f_hibrida import SRHibrido


class SRHParaleloSomaPonderada(SRHibrido):
    """
    Classe que representa um sistema de recomendação híbrido paralelo de soma ponderada.
    A lista de recomendação vem de uma combinação das listas de recomendação que são ordenadas por
    pesos ponderados de cada sistema de recomendação primário. 

    Args:
        alias (str): alias do sistema de recomendação
        SRs (List[SistemaRecomendacao]): lista de sistemas de recomendação primários
        pesos (Optional[List[int]], optional): lista de pesos de cada sistema de recomendação. 
            Defaults to None.
        n_recs (int, optional): número de itens a recomendar. Defaults to N_REC_JOA.
        n_tops (int, optional): número de itens a manter na memória. Defaults to N_REC_JOA;
        rec_alvo (bool, optional): se permite recomendar o item alvo. Defaults to False.
        func (int, optional): função de soma que será usada na agregação dos pesos dos sistemas. 
            Defaults to 0. Cada valor de func representa uma função:
            0 para função de escala linear: subtração da posição sobre o valor máximo
            1 para função de escala não linear: raiz quadrada da diferença sobre o valor máximo
            2 para função de escala logaritmica: inverso da posição
            3 para função de escala logaritmica: inverso da raiz quadrada da posição
    """

    def __init__(
        self,
        alias: str,
        SRs: List[SistemaRecomendacao],
        pesos: Optional[List[int]] = None,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
        func: int = 0
    ):
        self.auto_ajuste_pesos = False
        if pesos is None:
            pesos = [1 for sr in SRs]
            self.auto_ajuste_pesos = True
            self.acertos = [1. for sr in SRs]

        assert len(SRs) == len(pesos), (
            "A quantidade de Sistemas de Recomendacao deve ser igual à "
            f"quantidade de pesos :: {len(SRs)} <> {len(pesos)}"
        )
        sum_pesos = sum(pesos)
        self.pesos = [float(p)/sum_pesos for p in pesos]

        # A RECOMENDAÇÃO CONSIDERA O RANKING DOS ITENS PARA RECOMENDAR,
        # RANK APLICADO A UMA FUNÇÃO ESPECIFICA
        if func == 1:
            explicacao = "Raiz quadrada da diferença sobre o valor máximo"
            self.funcao = lambda i, tam: sqrt(tam - i) / sqrt(tam)
        elif func == 2:
            explicacao = "Inverso da posição"
            self.funcao = lambda i, tam: 1.0 / (i + 1)
        elif func == 3:
            explicacao = "Inverso da raiz quadrada da posição"
            self.funcao = lambda i, tam: 1.0 / sqrt(i + 1)
        else:
            explicacao = "Subtração da posição sobre o valor máximo"
            self.funcao = lambda i, tam: (tam - i) / tam
            func = 0

        self.func = func
        self.explicacao = explicacao

        nome = f"Filtragem Híbrida;Paralela;Soma Ponderada;Função {self.explicacao}"
        super().__init__(nome, alias, SRs, n_recs, n_tops, False, rec_alvo)

    def get_parametros_especificos(self):
        return (
            f"SRs:[{', '.join(map(lambda sr: sr.alias, self.sis_recs))}]"
            f", f:{self.func}"
            f", p:{[round(p, 3) for p in self.pesos]}"
            f", auto:{str(self.auto_ajuste_pesos)[0]}"
        )

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste):
        if self.auto_ajuste_pesos:
            sum_acertos = sum(self.acertos)
            self.pesos = [float(a)/sum_acertos for a in self.acertos]
            # refazer a variavel que guardas os parametros especificos que vão ser alterados:
            self.p_especs = self.get_parametros_especificos()
        
        super().ajustar(tempo_corrente, ctxt_test)

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        item_alvo = acesso.id_item
        listas_recs = [sr.recomendar(acesso, ctxto_u) for sr in self.sis_recs]

        # BOOSTING
        if self.auto_ajuste_pesos:
            item_seguinte = ctxto_u.prox_item_id
            for i, recs in enumerate(listas_recs):
                if item_seguinte in recs:
                    posicao = recs.index(item_seguinte) + 1
                    self.acertos[i] += 1./posicao

        dic_itens: Dict[int, float] = {}
        s_funcao = self.funcao
        for l_rec, peso in zip(listas_recs, self.pesos):
            tam = float(len(l_rec))
            for i, item in enumerate(l_rec):
                valor_r = s_funcao(i, tam)
                if item not in dic_itens:
                    dic_itens[item] = 0
                dic_itens[item] += valor_r * peso

        l_recs = nlargest(
            self.n_tops,
            dic_itens,
            key=lambda item: dic_itens.get(item, 0),
        )
        return self.pos_proces_l_rec(item_alvo, l_recs)
