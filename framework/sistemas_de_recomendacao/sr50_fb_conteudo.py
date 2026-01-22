#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe Sistemas de Recomendação de Filtragem de Conteúdo (SRFConteudo)"""

from typing import List, Dict, Optional, Set, Tuple
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from auxiliares.acesso import Acesso
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA
from auxiliares.itens import CatalogoItens
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao

# Colunas do DataFrame de conteúdo para serem utilizadas no sistema de recomendação
colunas_dict = {
    0: ['titulo'],
    1: ['url'],
    2: ["titulo_tratado"]
}

# Declaração dos modos de operação
SHORT_TERM = 'short-term'
MID_TERM = 'mid-term'
LONG_TERM = 'long-term'


class SRFBConteudo(SistemaRecomendacao):
    """
    Classe que implementa Sistemas de Recomendação de Filtragem Baseado em Conteúdo
    """

    df_conteudo_classe: pd.DataFrame = None  # type: ignore

    def __init__(
        self,
        filtragem='Filtragem Baseada em Conteúdo',
        alias: Optional[str] = None,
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
        max_sim: Optional[float] = None
    ) -> None:
        """Esta classe define o sistema de recomendação de filtragem baseado em conteúdo

        Args:
            params (Dict): dicionário de parâmetros, para inicialização do arquivo de conteúdo e
                do catálogo de itens.
            filtragem (str, optional): tipo de filtragem, para identificação do sistema de 
                recomendação. Defaults to 'Filtragem Baseada em Conteúdo'.
            alias (Optional[str], optional): alias do sistema de recomendação para o teste.
            n_recs (int, optional): número de itens para recomendar. 
                Defaults to N_REC_JOA.
            n_tops (int, optional): número de itens para manter na memória.
                Defaults to N_REC_JOA.
            rec_alvo (bool, optional): permitir recomendar o próprio item alvo.
                Defaults to False.
            col_cont (int, optional): coluna do DataFrame de conteúdo a ser utilizada.
                0: titulo, 1: url, 2: titulo_tratado (DEFAULT).
            modo_op (int, optional): modo de operação do sistema de recomendação. 
                0: short-term, 1: mid-term, 2: long-term (DEFAULT).
            func_sim (int, optional): função de similaridade. 
                1: tf-idf (DEFAULT), ELSE: countVectorizer.
            min_df (int, optional): min doc frequence, usado como filtro das features que entram na
                matriz de conteúdo. Valores de 0 a infinito. Defaults to 1.
            max_df (float, optional): max doc frequence, usado como filtro das features que entram
                na matriz de conteúdo. Valores de 0.0 a 1.0. Defaults to 1.0.
            max_f (Optional[int], optional): max features, usado como limiar das features que 
                entram na matriz de conteúdo. Defaults to None.
            max_c (Optional[int], optional): max caracteres, limiar do tamanho do perfil histórico 
                de conteúdo (sugestão 10_000). Defaults to None.
            min_sim (Optional[float], optional): min sim, usado no filtro de similaridade dos itens
                que são recomendados. Defaults to None.
            max_sim (Optional[float], optional): max sim, usado no filtro de similaridade dos itens
                que são recomendados. Defaults to None.
        """
        self.itens: CatalogoItens = ContextoTeste.get_instance().itens
        # memória acessos deve conter n_sessao_atual, perfil_conteudo e conjunto de item_ids_lidos
        self.m_sessoes: Dict[int, Tuple[str, Set[int]]] = {}

        # Parametros do Vetorizador
        vectorizer_args = {
            'min_df': min_df,
            'max_df': max_df,
            'max_features': max_f
        }
        self.contador = TfidfVectorizer(**vectorizer_args) if func_sim == 1 \
            else CountVectorizer(**vectorizer_args)

        self.m_op = [SHORT_TERM, MID_TERM, LONG_TERM][modo_op]
        self.max_fs = max_f
        self.max_df = max_df
        self.min_df = min_df
        self.max_carac = max_c
        self.min_sim = min_sim
        self.max_sim = max_sim

        if SRFBConteudo.df_conteudo_classe is None:
            nome_arq_cont = ContextoTeste.get_instance().nome_arq_cont
            df_cont_1 = pd.read_csv(nome_arq_cont, sep=";", header=0)
            print(
                f"\t {nome_arq_cont}\n"
                f"\tCarregado o DF de conteúdo, dimensões: {df_cont_1.shape}"
                f"\n\t\tcolunas: {list(df_cont_1.columns)}"
            )
            df_cont_1 = df_cont_1.set_index('id_novo')
            df_cont_1.fillna('', inplace=True)
            col_conteudo = colunas_dict.get(col_cont, 'titulo_tratado')

            df_cont_2 = pd.DataFrame()
            df_cont_2['ts_criacao'] = df_cont_1['ts_criacao']
            df_cont_2['conteudo'] = df_cont_1[col_conteudo]

            SRFBConteudo.df_conteudo_classe = df_cont_2

        self.col_cont = col_cont
        self.df_conteudo_classe = SRFBConteudo.df_conteudo_classe
        self.item_ids_conteudo = set(self.df_conteudo_classe.index)
        self.acessos = {}
        self.dados_ajustados = None

        nome_f = 'Similaridade de Cosseno ' + self.contador.__class__.__name__
        nome = f"{filtragem};{nome_f};{self.m_op.title()};{col_cont}"

        p_e = self.parametros_especificos()
        aleatorio = n_tops > n_recs
        if alias is None:
            alias = (
                f"50-FBC_NR{n_recs}_NT{n_tops}"
                f"{'_A' if aleatorio else ''}{'_RA' if rec_alvo else ''}"
                f"_CC{col_cont}_MO{self.m_op[0]}_FS{func_sim}"
                f"_DF({min_df}_{max_df})"
                f"{'_MF'+str(max_f) if max_f else ''}"
                f"{'_MC'+str(max_c) if max_c else ''}"
                f"{'_S('+str(min_sim)+'_'+str(max_sim)+')' if min_sim else ''}"
            )
        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, p_e)

    def parametros_especificos(self, n_itens=0, n_tokens=0) -> str:
        """Este método retorna os parâmetros específicos do sistema de recomendação

        Args:
            n_itens (int, optional): número de itens ajustados na matriz de conteudo. 
                Defaults to 0.
            n_tokens (int, optional): número de tokens ajustados na matriz de conteudo. 
                Defaults to 0.

        Returns:
            str: string com os parâmetros específicos do sistema
        """
        p_e = (
            f"cols: {colunas_dict.get(self.col_cont, 'titulo_tratado')}, "
            f"max_carac:{self.max_carac}, "
            f"doc_freq:[{self.min_df}, {self.max_df*100}%, "
            f"max_feats:{self.max_fs}], "
            f"matriz:[itens:{n_itens}, features:{n_tokens}], "
            f"similaridade:[{self.min_sim}-{self.max_sim}]"
        )
        return p_e

    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        """Este método acumula os acessos dos usuários para o cálculo da similaridade.
        Ele considera o modo de operação do sistema de recomendação para construir o perfil 
        do usuário.

        Args:
            acesso (Acesso): o acesso atual
            ctxto_u (ContextoUsuario): as informações do contexto do usuário
        """
        item_id = acesso.id_item
        user_id = acesso.id_usuario

        # caso último acesso do usuário, remover da memória de sessões
        if ctxto_u.n_acesso == ctxto_u.qtd_acessos:
            self.m_sessoes.pop(user_id, None)
            return
        # se o item não tem conteúdo, não é possível calcular a similaridade.
        if item_id not in self.item_ids_conteudo:
            return
        # se o dataframe de conteúdo não foi iniciado, não é possível acessar os conteúdos.
        if self.df_conteudo_classe is None:
            return

        # acumular o acesso do item
        # self.acessos[item_id] = self.acessos.get(item_id, 0) + 1

        # puxar histórico de conteúdo do usuário
        perfil_conteudo, itens_lidos = self.m_sessoes.get(user_id, ("", set()))

        # Havendo mudança de sessão e o modo de operação middle-term,
        # então o perfil de conteúdo deve ser zerado
        if self.m_op == MID_TERM and ctxto_u.prox_item_id is None:
            perfil_conteudo = ""
            itens_lidos = set()
        # Caso sem mudança de sessão e modo de operação não é short-term
        # então atualizar o perfil de conteúdo
        elif self.m_op != SHORT_TERM:
            itens_lidos.add(item_id)
            conteudo_item = str(
                self.df_conteudo_classe.loc[item_id, 'conteudo'])
            perfil_conteudo = (conteudo_item + " " +
                               perfil_conteudo)[:self.max_carac]
        # caso for short o perfil (histórico) de conteudo do usuário é sempre nulo

        self.m_sessoes[user_id] = (perfil_conteudo, itens_lidos)

    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        if self.df_conteudo_classe is not None:
            df_conteudo = self.df_conteudo_classe
        else:
            raise ValueError("df_conteudo_classe não foi definido")

        # Padrão: limitar o catálogo aos itens que existem até o tempo corrente + tempo de reajuste
        janela_max = tempo_corrente + ctxt_test.tempo_reajuste
        filtro = df_conteudo['ts_criacao'] <= janela_max
        df_ajustado = df_conteudo.loc[filtro, :]

        # Transformaçõa dos documentos originais em uma matriz TF-IDF
        tfidf_matrix = self.contador.fit_transform(df_ajustado['conteudo'])

        n_itens, n_tokens = tfidf_matrix.shape
        self.p_especs = self.parametros_especificos(n_itens, n_tokens)
        self.dados_ajustados = (tfidf_matrix, df_ajustado.index.tolist())

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        if self.df_conteudo_classe is None:
            return []
        if self.dados_ajustados is None:
            return []

        item_id = acesso.id_item
        user_id = acesso.id_usuario
        n_tops = self.n_tops
        tfidf_matrix, lista_ids = self.dados_ajustados

        if item_id not in self.item_ids_conteudo:
            if self.m_op == SHORT_TERM or user_id not in self.m_sessoes:
                return []
            conteudo_item = ""
        else:
            conteudo_item = str(
                self.df_conteudo_classe.loc[item_id, 'conteudo'])

        perfil_conteudo, itens_lidos = self.m_sessoes.get(user_id, ("", set()))
        perfil_conteudo = conteudo_item + " " + perfil_conteudo

        # Transforme o perfil de conteudo em uma matriz TF-IDF usando o vetorizador já treinado
        perfil_tfidf = self.contador.transform([perfil_conteudo])
        # Calcular a matriz de similaridade via cosseno
        sims = cosine_similarity(tfidf_matrix, perfil_tfidf)

        df_sim = pd.DataFrame(sims, index=lista_ids, columns=['sim_cont'])
        # Remova os itens por similaridade
        if self.min_sim is not None:
            df_sim = df_sim[df_sim['sim_cont'] >= self.min_sim]
        if self.max_sim is not None:
            df_sim = df_sim[df_sim['sim_cont'] <= self.max_sim]

        l_recs = []

        for item_id_similar in df_sim.sort_values(by='sim_cont', ascending=False).index:
            # for item_id_similar, sim in sorted_similarities:
            # Verifique se o índice não está nos índices já lidos
            if item_id_similar not in itens_lidos:
                l_recs.append(item_id_similar)

                # Se já encontrou os top-k maiores índices não lidos, pare
                if len(l_recs) >= n_tops:
                    break

        if self.aleatorio:
            l_recs = self.escolha_aleatoria(l_recs, l_recs.index)

        return self.pos_proces_l_rec(item_id, l_recs)
