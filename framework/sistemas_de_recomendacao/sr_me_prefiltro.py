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


class SRMEPreFiltro(SistemaRecomendacao):
    """
    Contextualização de sistema de recomendação vinculado a modelo estocástico via pré-filtragem.
    Essa classe é responsável por acumular os acessos e ajustar o modelo estocástico
    para gerar as recomendações. Ela utiliza um sistema de recomendação base (sis_rec) para
    realizar as recomendações filtradas pelo modelo estocástico. O modo de sugestões (modo_sugestoes)
    define como as sugestões serão geradas a partir do modelo estocástico.
    A classe herda de SistemaRecomendacao e implementa os métodos necessários para acumular
    acessos, ajustar o modelo e recomendar itens com base no histórico de categorias do usuário.
    """

    def __init__(
        self,
        sis_rec: SistemaRecomendacao,
        modelo_estocastico: ModeloEstocastico,
        modo_sugestoes: int,
    ) -> None:
        """Esta classe define o sistema de recomendação que utiliza um modelo estocástico como
        pré-filtro

        Args:
            sis_rec (SistemaRecomendacao): sistema de recomendação a ser utilizado
            modelo (ModeloEstocastico): modelo estocástico a ser utilizado
            modo_sugestoes (int): modo de sugestões a ser utilizado
        """
        self.modo_sugestoes = modo_sugestoes
        self.list_srs = [deepcopy(sis_rec) for _ in modelo_estocastico.categorias]
        self.mod_est = deepcopy(modelo_estocastico)
        ctx_test = ContextoTeste.get_instance()
        self.hist_categ_usuario: Dict[int, List[int]] = ctx_test.hist_categ_usuario
        alias = (
            f"{sis_rec.alias}_{modelo_estocastico.sigla}"
            f"_PreF_m{self.modo_sugestoes}"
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
        self.list_srs[categoria].acumular(acesso, ctxto_u)
        historico = self.hist_categ_usuario.get(acesso.id_usuario, [])
        instante = len(historico)
        self.mod_est.count_acesso(historico, instante, categoria)

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        for sr in self.list_srs:
            sr.ajustar(tempo_corrente, ctxt_test)
        self.mod_est.fit()
        # self.mod_est.salvar_modelo('JOA', ctxt_test.fold_atual, "pre")

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        # Recupera histórico de categorias do usuário e adiciona a nova categoria
        historico = self.hist_categ_usuario.get(acesso.id_usuario, [])
        sessao = historico + [acesso.categoria_item]
        sugestoes = self.get_sugestoes(self.mod_est, self.modo_sugestoes, sessao)

        recs = []
        for categoria, contagem in sugestoes.items():
            # pega 'contagem' recomendações da lista correspondente à categoria
            recs += self.list_srs[categoria].recomendar(acesso, ctxto_u)[:contagem]

        return recs
