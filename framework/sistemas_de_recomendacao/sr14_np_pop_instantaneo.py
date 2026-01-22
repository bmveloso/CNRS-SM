#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos recomendadores não-personalizados baseados em Popularidade"""

from heapq import heapify, heappush, heappop
from typing import Iterator, List, Optional, Tuple, Dict
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA
from sistemas_de_recomendacao.sr10_np_popularidade import SRPopularidade


class SRPopularidadeInstantanea(SRPopularidade):
    """Classe do Sistema de Recomendação Não-Personalizado de Popularidade dos Itens.
    Esta versão é ajustada instantaneamente, a cada acess, mantendo a lista de itens mais populares.
    """

    def __init__(
        self,
        nome: str = "Não-Personalizado;Popularidade;Reajuste Instantâneo;Sem Decaimento",
        alias: Optional[str] = None,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
    ) -> None:
        """Esta classe define o Sistema de Recomendação Não-Personalizado de Popularidade

        Args:
            nome (str, optional): nome do sistema.
                Defaults to "Não-Personalizado;Popularidade;Sem Reajustes;Sem Decaimento;".
            alias (str): alias do sistema de recomendação para o teste
            n_recs (int, optional): Número de itens para recomendar. Defaults to N_REC_JOA.
            n_tops (int, optional): Número de itens para manter na memória. Defaults to N_REC_JOA.
            rec_alvo (bool, optional): Permitir recomendar o próprio item alvo. Defaults to False.
        """
        aleatorio = n_tops > n_recs
        if alias is None:
            alias = (
                f"14-POP_Inst_NR{n_recs}_NT{n_tops}"
                f"{'_A' if aleatorio else ''}{'_RA' if rec_alvo else ''}"
            )
        super().__init__(nome, alias, n_recs, n_tops, rec_alvo)
        self.lista_top_itens: List[Tuple[int, int]] = []
        # Mapeia item_id -> índice na lista_top_itens
        self._top_itens_map: Dict[int, int] = {}

    def get_parametros_especificos(self) -> str:
        return ""

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        item_id = acesso.id_item
        self.acessos[item_id] = self.acessos.get(item_id, 0) + 1
        score = self.acessos[item_id]

        if item_id in self._top_itens_map:
            # Atualiza diretamente o heap e refaz a ordenação mínima
            index = self._top_itens_map[item_id]
            # Heap usa valor negativo para inverter a ordem
            self.lista_top_itens[index] = (-score, item_id)
            heapify(self.lista_top_itens)  # Reordena o heap
        else:
            # Se ainda há espaço no heap, insere diretamente
            if len(self.lista_top_itens) < self.n_tops:
                heappush(self.lista_top_itens, (-score, item_id))
                self._top_itens_map[item_id] = len(self.lista_top_itens) - 1
            else:
                # Verifica se o item tem score maior que o menor do heap
                if -self.lista_top_itens[0][0] < score:
                    # Remove o item menos popular
                    removed = heappop(self.lista_top_itens)
                    self._top_itens_map.pop(removed[1], None)  # Remove do índice
                    heappush(self.lista_top_itens, (-score, item_id))
                    self._top_itens_map[item_id] = len(self.lista_top_itens) - 1

        # Atualiza a lista de top itens
        self.top_itens = [
            item_id for _, item_id in sorted(self.lista_top_itens, reverse=True)
        ]
