#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos recomendadores não-personalizados baseados em Recência"""

from heapq import nlargest
from typing import Dict, List, Optional
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA, SEGUNDOS_UM_DIA, recencia_to_str
from auxiliares.my_decorators import pre_processor_recs
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao


class SRRecencia(SistemaRecomendacao):
    """Sistema de Recomendação não personalizado de Recência dos itens"""

    def __init__(
        self,
        nome: str = "Não Personalizado;Recência;Sem Reajustes;",
        alias: Optional[str] = None,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
        lim_rec: int = SEGUNDOS_UM_DIA,
    ) -> None:
        """Esta classe define o sistema de recomendação não personalizado de Recência dos itens

        Args:
            nome (str, optional): nome do sitema;
                Defaults to "Não Personalizado;Recência;Com Ajuste Temporal;".
            alias (str): alias do sistema de recomendação para o teste;
            n_recs (int, optional): Número de itens para recomendar.
                Defaults to N_REC_JOA;
            n_tops (int, optional): Número de itens para manter na memória.
                Defaults to N_REC_JOA;
            rec_alvo (bool, optional): Permitir recomendar o próprio item alvo.
                Defaults to False;
            lim_rec (int, optional): limiar de recencia. Defaults to SEGUNDOS_UM_DIA.
        """
        # num acessos dos itens recentes
        self.acessos_itens: Dict[int, int] = {}
        self.lim_recencia = lim_rec
        p_e = self.get_parametros_especificos()
        aleatorio = n_tops > n_recs
        self.top_recentes: List[int] = []
        if alias is None:
            alias = (
                f"20-REC_NR{n_recs}_NT{n_tops}"
                f"{'_A' if aleatorio else ''}{'_RA' if rec_alvo else ''}"
                f"_LR{recencia_to_str(lim_rec)}"
            )
        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e)

    def get_parametros_especificos(self) -> str:
        """Este método retorna os parâmetros específicos do sistema de recomendação"""
        return f"lim_rec:{self.lim_recencia}"

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        item_alvo = acesso.id_item
        s_itens = self.acessos_itens
        # somente contabiliza os acessos a itens dentro da janela de recencia
        # caso o item já tenha sido incluso, vamos contabilizar os outros acessos:
        if item_alvo in s_itens:
            cont, ts_criacao = s_itens[item_alvo]
            s_itens[item_alvo] = (cont + 1, ts_criacao)
            return
        # caso o item nunca foi incluso no dicionário, vamos verificar se está dentro da janela de recência
        ts_criacao = ContextoTeste.get_instance().itens.get_ts_criacao(item_alvo)
        if acesso.ts_corrente - ts_criacao < self.lim_recencia:
            s_itens[item_alvo] = (1, ts_criacao)

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        limite_inferior = tempo_corrente - self.lim_recencia
        s_itens = self.acessos_itens

        # 1. Remover itens que deixaram de ser recentes
        itens_recentes = {
            item: (cont, ts_criacao)
            for item, (cont, ts_criacao) in s_itens.items()
            if ts_criacao >= limite_inferior
        }

        # atualiza a estrutura final
        self.acessos_itens = itens_recentes

        if not itens_recentes:
            self.top_recentes = []
            return

        # 2. Selecionar top-K por contagem (mesma lógica original)
        def get_peso(item):
            return itens_recentes[item][0]

        self.top_recentes = nlargest(self.n_tops, itens_recentes.keys(), key=get_peso)

    @pre_processor_recs
    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        item_alvo = acesso.id_item
        s_n_recs = self.n_recs
        top_itens = self.top_recentes
        if self.aleatorio and len(top_itens) > s_n_recs:

            s_a_itens = self.acessos_itens

            def get_pesos(item: int) -> int:
                return s_a_itens.get(item, 0)

            l_recs = self.escolha_aleatoria(top_itens, get_pesos)
        else:
            l_recs = top_itens[:s_n_recs]

        return self.pos_proces_l_rec(item_alvo, l_recs)

    def str_top_itens(self, l_recs: List[int]) -> str:
        """Este método retorna uma string com os itens mais recentes

        Args:
            l_recs (List[int]): a lista de recomendações

        Returns:
            str: uma string com os itens mais recentes
        """
        s_itens = self.acessos_itens
        return " ".join(map(lambda item: f"{item}({s_itens[item]})", l_recs))

    def item_e_recente(self, item_alvo: int, rec_k: Optional[int] = None) -> bool:
        """Este método é utilizado para verificar se o item alvo é recente

        Args:
            item_alvo (int): id do item alvo
            rec_k (Optional[int], optional): limiar de recência a ser considerado.
                Defaults to None.

        Returns:
            bool: retorna se o item é recente ou não
        """
        return item_alvo in self.top_recentes[:rec_k]
