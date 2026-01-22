#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos sistemas de recomendações que utilizam os modelos estocásticos
como pré-filtro para as recomendações"""

from copy import deepcopy
from typing import Dict, List
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao
from modelos_estocasticos.modelo_estocastico import ModeloEstocastico


class SRMEPosFiltro(SistemaRecomendacao):
    """
    Classe do sistema de recomendação não personalizado de Popularidade dos itens
    Esta versão é ajustada tem tempos em tempos
    """

    def __init__(
        self,
        sis_rec: SistemaRecomendacao,
        modelo_estocastico: ModeloEstocastico,
        modo_sugestoes: int,
    ) -> None:
        """Esta classe define o sistema de recomendação que utiliza modelo estocástico como
        pré-filtro

        Args:
            sis_rec (SistemaRecomendacao): sistema de recomendação a ser utilizado
            modelo (ModeloEstocastico): modelo estocástico a ser utilizado
            modo_sugestoes (int): modo de sugestões a ser utilizado
        """
        self.modo_sugestoes = modo_sugestoes
        self.sis_rec = deepcopy(sis_rec)
        self.mod_est = deepcopy(modelo_estocastico)
        ctx_test = ContextoTeste.get_instance()
        self.hist_categ_usuario: Dict[int, List[int]] = ctx_test.hist_categ_usuario
        alias = (
            f"{sis_rec.alias}_{modelo_estocastico.sigla}"
            f"_PosF_m{self.modo_sugestoes}"
        )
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
            sis_rec.aleatorio,
            sis_rec.rec_alvo,
            p_e,
        )

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        categoria = acesso.categoria_item
        self.sis_rec.acumular(acesso, ctxto_u)
        historico = self.hist_categ_usuario.get(acesso.id_usuario, [])
        instante = len(historico)
        self.mod_est.count_acesso(historico, instante, categoria)

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        self.sis_rec.ajustar(tempo_corrente, ctxt_test)
        self.mod_est.fit()
        # self.mod_est.salvar_modelo('JOA', ctxt_test.fold_atual, "pos")

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        # Recupera histórico de categorias do usuário e adiciona a nova categoria
        historico = self.hist_categ_usuario.get(acesso.id_usuario, [])
        sessao = historico + [acesso.categoria_item]
        sugestoes = self.get_sugestoes(self.mod_est, self.modo_sugestoes, sessao)

        recs = []
        max_recs = self.get_num_recs_avaliar()

        generator_recs = self.sis_rec.start_recs(acesso, ctxto_u)
        get_categoria = ContextoTeste.get_instance().itens.get_categoria

        for rec_item in generator_recs:
            categoria_item = get_categoria(rec_item)

            if sugestoes.get(categoria_item, 0) > 0:
                recs.append(rec_item)
                sugestoes[categoria_item] -= 1
                if len(recs) >= max_recs:
                    break

        return recs
