#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos sistemas de recomendações que utilizam os modelos estocásticos
como pré-filtro para as recomendações"""

from collections import defaultdict
from copy import deepcopy
from heapq import nlargest
from operator import itemgetter
from typing import Dict, List
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao
from sistemas_de_recomendacao.sr20_np_recencia import SRRecencia
from modelos_estocasticos.modelo_estocastico import ModeloEstocastico


class SRMEMixedRec(SistemaRecomendacao):
    """
    Classe do sistema de recomendação que utiliza modelo estocástico de forma mista
    para filtrar as sugestões de itens a serem recomendados, implementanda para Recência.
    """

    def __init__(
        self, sis_rec: SRRecencia, modelo_estocastico: ModeloEstocastico
    ) -> None:
        """Esta classe define o sistema de recomendação que utiliza modelo estocástico de forma
        mista para filtrar as sugestões de itens a serem recomendados.

        Args:
            sis_rec (SistemaRecomendacao): sistema de recomendação a ser utilizado
            modelo (ModeloEstocastico): modelo estocástico a ser utilizado
        """
        self.list_srs = [deepcopy(sis_rec) for _ in modelo_estocastico.categorias]
        # ?? aumentar o n_recs e n_top por categoria ??
        # isto pode melhorar a parte que faz a rerank ponderado por categoria na recomendação

        self.mod_est = deepcopy(modelo_estocastico)
        ctx_test = ContextoTeste.get_instance()
        self.hist_categ_usuario: Dict[int, List[int]] = ctx_test.hist_categ_usuario
        alias = f"{sis_rec.alias}_{modelo_estocastico.sigla}_Mixed2"
        p_e = sis_rec.p_especs
        if p_e and p_e != "":
            p_e = f"ME:{modelo_estocastico.nome}, {p_e}"
        else:
            p_e = f"ME:{modelo_estocastico.nome}"

        super().__init__(
            sis_rec.nome,
            alias,
            sis_rec.get_num_recs_avaliar(),
            sis_rec.get_num_top_avaliar(),
            sis_rec.rec_alvo,
        )

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        categoria = acesso.categoria_item
        self.list_srs[categoria].acumular(acesso, ctxto_u)
        historico = self.hist_categ_usuario.get(acesso.id_usuario, [])
        instante = len(historico)
        self.mod_est.count_acesso(historico, instante, categoria)

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        for sr in self.list_srs:
            sr.ajustar(tempo_corrente, ctxt_test)
        self.mod_est.fit()

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        # Recupera histórico de categorias do usuário e adiciona a nova categoria
        historico = self.hist_categ_usuario.get(acesso.id_usuario, [])
        probs = self.mod_est.get_probabilidades([*historico, acesso.categoria_item])

        scores = defaultdict(float)
        expoente = -1.0 / self.list_srs[0].get_num_recs_avaliar()  # 1/(x^e) == x^-e

        # Para cada categoria, solicitar recomendações e atribuir score ponderado
        for prob_cat, sr in zip(probs, self.list_srs):
            for pos, item_id in enumerate(sr.recomendar(acesso, ctxto_u), 1):
                # Ponto de melhoria, testar outras funções
                # scores[item_id] = (1.0 / pos) * prob_cat
                scores[item_id] = (pos**expoente) * prob_cat

        if not scores:
            return []

        # Ordena os itens pelos maiores valores finais
        top_itens = nlargest(self.n_tops, scores.items(), key=itemgetter(1))
        return self.pos_proces_l_rec(
            acesso.id_item, [item_id for item_id, _ in top_itens]
        )
