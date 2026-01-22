#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe Sistemas de Recomendação de Filtragem de Conteúdo (SRFConteudo)"""

from typing import Optional
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.constantes import N_REC_JOA, SEGUNDOS_UM_MES, recencia_to_str
from sistemas_de_recomendacao.sr50_fb_conteudo import SRFBConteudo, colunas_dict


class SRFHContRec(SRFBConteudo):
    """Classe que implementa Sistemas de Recomendação de Filtragem Híbrida Monolítica 
    de Conteúdo e Recência"""

    def __init__(
        self,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        rec_alvo: bool = False,
        # 0: titulo, 1: url, 2: titulo_tratado (DEFAULT)
        col_cont: int = 2,
        # 0: short-term, 1: mid-term, 2: long-term (DEFAULT)
        modo_op: int = 2,
        func_sim: int = 1,               # 0: cosseno, 1: tf-idf (DEFAULT)
        # min doc frequence, usado como filtro das features que entram na matriz de conteúdo
        min_df: int = 1,
        # max doc frequence, usado como filtro das features que entram na matriz de conteúdo
        max_df: float = 1.0,
        # max features, usado como limiar das features que entram na matriz de conteúdo
        max_f: Optional[int] = None,
        # max caracteres, limiar do tamanho do perfil histórico de conteúdo (sugestão 10_000)
        max_c: Optional[int] = None,
        # min sim, usado no filtro de similaridade dos itens que são recomendados
        min_sim: Optional[float] = None,
        # max sim, usado no filtro de similaridade dos itens que são recomendados
        max_sim: Optional[float] = None,
        # delta min ts, usado no filtro temporal dos itens que entram na matriz de conteúdo
        d_min_ts: int = SEGUNDOS_UM_MES,
        # delta max ts, usado no filtro temporal dos itens que entram na matriz de conteúdo
        d_max_ts: int = 0
    ) -> None:

        self.d_min_ts = d_min_ts
        self.d_max_ts = d_max_ts
        alias = (
            f"52-FBC+Rec_NR{n_recs}_NT{n_tops}"
            f"{'_A' if n_tops > n_recs else ''}{'_RA' if rec_alvo else ''}"
            f"_CC{col_cont}_MO{['S', 'M', 'L'][modo_op]}_FS{func_sim}"
            f"_DF({min_df}_{max_df})"
            f"{'_MF'+str(max_f) if max_f else ''}"
            f"{'_MC'+str(max_c) if max_c else ''}"
            f"{'_S('+str(min_sim)+'_'+str(max_sim)+')' if min_sim else ''}"
            f"_D({recencia_to_str(d_min_ts)}-{recencia_to_str(d_max_ts)})"
        )

        super().__init__(
            'Filtragem Híbrida Monolítica de Conteúdo e Recência',
            alias, n_recs, n_tops, rec_alvo, col_cont, modo_op, func_sim,
            min_df, max_df, max_f, max_c, min_sim, max_sim)

    def parametros_especificos(self, n_itens=0, n_tokens=0) -> str:
        p_e = (
            f"cols: {colunas_dict.get(self.col_cont, 'titulo_tratado')}, "
            f"max_carac:{self.max_carac}, "
            f"doc_freq:[{self.min_df}, {self.max_df*100}%, "
            f"max_feats:{self.max_fs}], "
            f"deltas_rec:[{self.d_min_ts}, {self.d_max_ts}], "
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
        # Caso haja delta máximo de tempo, aumentar o limiar
        janela_max = tempo_corrente + ctxt_test.tempo_reajuste + self.d_max_ts
        filtro = df_conteudo['ts_criacao'] <= janela_max
        df_ajustado = df_conteudo.loc[filtro, :]

        # Se haver um delta mínimo de tempo,
        # limitar o catálogo aos itens que existem após o tempo corrente - d_min_ts
        df_ajustado = df_ajustado[df_ajustado['ts_criacao'] > (
            tempo_corrente - self.d_min_ts)]

        # Transformaçõa dos documentos originais em uma matriz TF-IDF
        tfidf_matrix = self.contador.fit_transform(df_ajustado['conteudo'])

        n_itens, n_tokens = tfidf_matrix.shape
        self.p_especs = self.parametros_especificos(n_itens, n_tokens)
        self.dados_ajustados = (tfidf_matrix, df_ajustado.index.tolist())

    # o metodo recomendar será o mesmo da classe mãe
