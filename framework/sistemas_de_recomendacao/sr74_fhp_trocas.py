#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Sistemas de Recomendação de Filtragem Híbrida Paralela
baseado em hibridização das recomendações por trocas de contexto."""

from typing import List, Optional
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.constantes import N_REC_JOA
from auxiliares.contexto_usuario import ContextoUsuario
from metricas_avalicao.classificador_usuarios import ClassificadorUsuarios
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao
from sistemas_de_recomendacao.sr70_f_hibrida import SRHibrido


class SRHParaleloTrocas(SRHibrido):
    """
    Classe que define um sistema de recomendação híbrido paralelo de trocas.
    Dependendo da classificação do usuário, um dos sistemas de recomendação primário é selecionado
    para gerar a lista de recomendações. Por default, o primeiro sistema de recomendação primário
    é utilizado no caso de cold-start do sistema primário selecionado.

    Args:
        alias (str): alias do sistema de recomendação
        SRs (List[SistemaRecomendacao]): lista de sistemas de recomendação primários,
            o primeiro SR dessa lista será utilizado sempre no caso de cold-start;
        classif (ClassificadorUsuarios): classificador de usuários que classifica o acesso do
            usuário dado algum contexto;
        ordem (Optional[List[int]], optional): lista dos indices dos sistema primario para cada
            classificação. Defaults to None. Caso None, será realizado um ajuste automático;
        n_recs (int, optional): número de itens a recomendar. Defaults to N_REC_JOA;
        n_tops (int, optional): número de itens a manter na memória. Defaults to N_REC_JOA;
        rec_alvo (bool, optional): se permite recomendar o item alvo. Defaults to False.
    """

    def __init__(
        self,
        alias: str,
        SRs: List[SistemaRecomendacao],
        classif: ClassificadorUsuarios,
        ordem: Optional[List[int]] = None,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
    ):
        n_sisrecs = len(SRs)
        assert n_sisrecs > 0, "É necessário pelo menos um sis_rec na lista SRs"

        n_class = classif.get_n_class()
        self.auto_ajuste_ordem = False
        if ordem is None:
            ordem = [-1 for _ in range(n_class)]
            self.auto_ajuste_ordem = True
            self.acertos = {c: [1.0 for _ in SRs] for c in range(n_class)}
        else:
            for index in ordem:
                assert index >= 0 and index < n_sisrecs, (
                    f"Identificado indice fora do range (0-{n_sisrecs}): {index}"
                    " na lista de ordem dos sistemas de recomendação"
                )
        assert len(ordem) == n_class, (
            "A quantidade de indices deve ser igual à quantidade "
            "de classes que a função de classificação pode retornar"
            f":: {ordem} <> {n_class}"
        )
        self.classif = classif
        self.ordem = ordem
        nome = f"Filtragem Híbrida;Paralela;Trocas;{str(classif)}"
        super().__init__(nome, alias, SRs, n_recs, n_tops, False, rec_alvo)

    def get_parametros_especificos(self):
        """Este método gera uma string com os parametros especificos do sistema de recomendação

        Returns:
            str: descrição dos parametros especificos como stringacertos
        """
        auto = self.auto_ajuste_ordem
        aux = (
            f"SRs:[{', '.join(map(lambda sr: sr.alias, self.sis_recs))}]"
            # f", c:{str(self.classif)}"
            f", o:{self.ordem}"
            f", auto:{str(auto)[0]}"
        )
        if auto:
            acer = [[round(v, 3) for v in l] for c, l in self.acertos.items()]
            aux = f"{aux}, acertos:{acer}"
        return aux

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste):
        if self.auto_ajuste_ordem:
            for classe, l_acertos in self.acertos.items():
                self.ordem[classe] = l_acertos.index(max(l_acertos))
            # refazer a variavel que guardas os parametros especificos que vão ser alterados:
            self.p_especs = self.get_parametros_especificos()

        super().ajustar(tempo_corrente, ctxt_test)

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        item_alvo = acesso.id_item
        listas_recs = [sr.recomendar(acesso, ctxto_u) for sr in self.sis_recs]
        classe = self.classif.classificar(acesso, ctxto_u)

        # BOOSTING
        if self.auto_ajuste_ordem:
            s_acertos = self.acertos
            item_seguinte = ctxto_u.prox_item_id
            for i, l_recs in enumerate(listas_recs):
                if item_seguinte in l_recs:
                    posicao = l_recs.index(item_seguinte) + 1
                    s_acertos[classe][i] += 1.0 / posicao

        index_sr = max(self.ordem[classe], 0)
        l_recs = listas_recs[index_sr]
        # Se cold-start, recomendar usando o primeiro SR da lista
        if index_sr > 0 and len(l_recs) == 0:
            l_recs = listas_recs[0]
        return self.pos_proces_l_rec(item_alvo, list(l_recs))
        # refazendo a lista de recomendações para evitar erro de referência a mesma memória
