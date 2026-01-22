#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe Sistemas de Recomendação de Filtragem de Conteúdo (SRFConteudo)"""

from typing import Optional
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.constantes import N_REC_JOA
from sistemas_de_recomendacao.sr50_fb_conteudo import SRFBConteudo, colunas_dict


class SRFHContPop(SRFBConteudo):
    """Classe que implementa Sistemas de Recomendação de Filtragem Híbrida Monolítica 
    de Conteúdo e Popularidade"""

    def __init__(
        self,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
        col_cont: int = 2,
        modo_op: int = 2,
        func_sim: int = 1,
        min_df: int = 1,
        max_df: float = 1.0,
        max_f: Optional[int] = None,
        max_c: Optional[int] = None,
        min_sim: Optional[float] = None,
        max_sim: Optional[float] = None,
        min_pop: int = 1,
        max_pop: int = 100_000
    ) -> None:

        self.min_pop = min_pop
        self.max_pop = max_pop

        alias = (
            f"51-FBC+Pop_NR{n_recs}_NT{n_tops}"
            f"{'_A' if n_tops > n_recs else ''}{'_RA' if rec_alvo else ''}"
            f"_CC{col_cont}_MO{['S', 'M', 'L'][modo_op]}_FS{func_sim}"
            f"_DF({min_df}_{max_df})"
            f"{'_MF'+str(max_f) if max_f else ''}"
            f"{'_MC'+str(max_c) if max_c else ''}"
            f"{'_S('+str(min_sim)+'_'+str(max_sim)+')' if min_sim else ''}"
            f"_P({min_pop}_{max_pop})"
        )

        super().__init__(
            'Filtragem Híbrida Monolítica de Conteúdo e Popularidade',
            alias, n_recs, n_tops, rec_alvo, col_cont, modo_op, func_sim,
            min_df, max_df, max_f, max_c, min_sim, max_sim
        )

    def parametros_especificos(self, n_itens=0, n_tokens=0) -> str:
        p_e = (
            f"cols: {colunas_dict.get(self.col_cont, 'titulo_tratado')}, "
            f"max_carac:{self.max_carac}, "
            f"doc_freq:[{self.min_df}, {self.max_df*100}%, "
            f"max_feats:{self.max_fs}], "
            f"pop:[{self.min_pop}-{self.max_pop}], "
            f"matriz:[itens:{n_itens}, features:{n_tokens}], "
            f"similaridade:[{self.min_sim}-{self.max_sim}]"
        )
        return p_e

    # o metodo acumular vai ser o mesmo da classe mãe

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        if self.df_conteudo_classe is not None:
            df_conteudo = self.df_conteudo_classe
        else:
            raise ValueError("df_conteudo_classe não foi definido")

        # Padrão: limitar o catálogo aos itens que existem até o tempo corrente + tempo de reajuste
        janela_max = tempo_corrente + ctxt_test.tempo_reajuste
        filtro = df_conteudo['ts_criacao'] <= janela_max
        df_ajustado = df_conteudo.loc[filtro, :]

        # Remova itens com popularidade fora do intervalo [min_pop, max_pop]
        itens_ids_remover = set()
        itens_ids_remover_add = itens_ids_remover.add
        get_clicks = ctxt_test.itens.get_clicks
        min_pop = self.min_pop
        max_pop = self.max_pop
        for item_id in df_ajustado.index:
            pop = get_clicks(item_id)
            if pop < min_pop or pop > max_pop:
                itens_ids_remover_add(item_id)
        df_ajustado = df_ajustado[~df_ajustado.index.isin(itens_ids_remover)]

        # Transformaçõa dos documentos originais em uma matriz TF-IDF
        tfidf_matrix = self.contador.fit_transform(df_ajustado['conteudo'])

        n_itens, n_tokens = tfidf_matrix.shape
        self.p_especs = self.parametros_especificos(n_itens, n_tokens)
        self.dados_ajustados = (tfidf_matrix, df_ajustado.index.tolist())

    # o metodo recomendar será o mesmo da classe mãe
