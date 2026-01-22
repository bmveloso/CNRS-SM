#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define as classes de objetos: itens e catálogo de itens"""

import itertools
from typing import Generator, Dict, Iterator, List, Optional, Tuple
from math import log
from auxiliares.constantes import (
    N_CATEG_AJUSTADAS,
    N_CATEG_ORIGINAIS,
    N_CATEG_SEMI_AJUS,
)
from collections import deque


class Item:
    """Classe que define um Item.
    Cada item possui um ts_criacao,
    informações do codigo das categorias: cat_10, subcat_30, subsubcat_82,
    e o numero de vezes que foi acessado (n_clicks).
    Adicionalmente, possui um dicionário de recomendações por posição (recs_by)."""

    def __init__(self, ts_criacao: int, cod_categ: int, n_clicks=0):
        """Método construtor de um objeto Iten.
        Args:
            ts_criacao (int): timestamp de criação do item.
            cod_categ (int): valor do codigo das categoria e subdivisões.
            n_clicks (int, optional): número de clicks que o item recebeu. Defaults to 0.
        """
        self.ts_criacao = ts_criacao
        self.cod_categ = cod_categ
        self.n_clicks = n_clicks
        self.recs_by: Dict[int, List[int]] = {}

    def categoria(self, nivel=0) -> int:
        """Método que retorna o valor inteiro do índice da categoria do item.
        O cod_categoria é um inteiro de 6 dígitos, onde:
            1º dígito: informa a categoria de 10 valores (0-9)
            2º e 3º dígitos: informam a sub-categoria de 30 valores
            4º e 5º dígitos: informam a subsub-categoria de 82 valores

        dado um nível de categorização, retorna o valor da categoria correspondente:
            nível 0: categoria entre 10 valores
            nível 1: sub-categoria entre 30 valores
            nível 2: subsub-categoria entre 82 valores
        """
        if nivel == 0:
            return self.cod_categ // 10_000
        if nivel == 1:
            return (self.cod_categ // 100) % 100
        # if nivel == 2:
        return self.cod_categ % 100

    def __str__(self) -> str:
        return (
            f"Item(ts={self.ts_criacao}"
            f", categ={self.cod_categ}"
            f", n_clicks={self.n_clicks})"
        )


class CatalogoItens:
    """Classe para armazenar os itens e outras informações relativas aos itens como
    o total de clicks por exemplos.
    Essa classe possue lógica de implementação para ler os itens aos poucos
    e otimização para manter as similaridades já calculadas em memória"""

    def __init__(self, nome_arq_itens: str, n_linhas=1_000, nivel=0):
        """Método construtor do container de Itens.

        Args:
            nome_arq_itens (str): nome do arquivo de itens.
            n_linhas (int, optional): número de linhas que devem ser lidas em cada operação de \
                acesso a fonte de dados no arquivo. Defaults to 10.
            nivel (int, optional): nível de categorização dos itens. Defaults to 0.
        """
        self.nome_arq_itens = nome_arq_itens
        self.nivel = nivel
        self.d_itens: Dict[int, Item] = {}
        self.n_total_clicks: int = 0
        self.min_ts_carregado = 999_999_999
        self.max_ts_carregado = -1
        self.pilha_itens_id = deque()  # pilha de itens para otimização de recomendações
        # tamanho da lista de recomendações por chave do SR
        self.n_recs_by: Dict[int, int] = {}

        self.carregar_itens = self.ler_itens(n_linhas)
        next(self.carregar_itens)

    def set_dict_nrecsby(self, n_recs_by: Dict[int, int]) -> None:
        """Este método seta o dicionário de recomendações por chave do SR.

        Args:
            n_recs_by (Dict[int, int]): dicionário de recomendações por chave do SR.
        """
        self.n_recs_by = n_recs_by

    def ler_itens(self, n_linhas=100) -> Generator[int, None, None]:
        """Este método lê os itens do arquivo de itens carregando-os em memória.

        Args:
            n_linhas (int, optional): número de linhas a serem lidas em cada acesso de leitura.
                Leitura por blocos. Defaults to 1_000.

        Yields:
            int: expressão geradora que retorna o tempo máximo carregado em cada iteração
        """
        with open(self.nome_arq_itens, "r", encoding="utf-8") as arquivo_itens:
            next(arquivo_itens)  # Pular cabeçalho
            while True:
                # Lê um bloco de linhas
                bloco = list(itertools.islice(arquivo_itens, n_linhas))
                if not bloco:
                    return

                # Processar os itens em lote para melhor eficiência
                ts_anterior = self.max_ts_carregado
                min_ts_carregado = self.min_ts_carregado
                max_ts_carregado = self.max_ts_carregado
                for linha in bloco:
                    item_id, ts, cod_categ = map(int, linha.split(";"))
                    if ts == ts_anterior:
                        ts += 1
                    ts_anterior = ts
                    novo_item = Item(ts, cod_categ)
                    self.d_itens[item_id] = novo_item
                    self.pilha_itens_id.append(item_id)
                    min_ts_carregado = min(min_ts_carregado, ts)
                    max_ts_carregado = max(max_ts_carregado, ts)

                self.min_ts_carregado = min_ts_carregado
                self.max_ts_carregado = max_ts_carregado
                yield self.max_ts_carregado

    def atualiza_itens_tsmax(self, ts_max: int) -> None:
        """Este método atualiza os itens em memória até atingir um determinado timestamp.

        Args:
            ts_max (int): valor máximo de timestamp para atualizar os itens
        """
        try:
            while self.max_ts_carregado <= ts_max:
                next(self.carregar_itens)
        except StopIteration:
            pass  # Evita erro caso já tenha carregado todos os itens

    def get_ids(self, ts_max: int = -1) -> Iterator[int]:
        """Este método retorna todos os IDs dos itens carregados em memória.

        Args:
            ts_max (int, optional): valor máximo de timestamp. Defaults to -1.

        Returns:
            List[int]: uma visualização dos ids dos itens como uma lista
        """
        self.atualiza_itens_tsmax(ts_max)
        return iter(self.d_itens.keys())

    def atualiza_itens_item_id(self, item_id: int) -> None:
        """Este método atualiza os itens até que um determinado item seja carregado

        Args:
            item_id (int): identificador do item que deve estar em memória
        """
        try:
            while item_id not in self.d_itens:
                self.max_ts_carregado = next(self.carregar_itens)
        except StopIteration:
            pass  # Evita erro caso já tenha carregado todos os itens

    def get_ts_criacao(self, item_id: int) -> int:
        """Este método retorna o timestamp de um item.

        Args:
            item_id (int): identificador do item.

        Returns:
            int: timestampo do item alvo (argumento item_id)
        """
        self.atualiza_itens_item_id(item_id)
        return self.d_itens[item_id].ts_criacao

    def get_categoria(self, item_id: int) -> int:
        """Este método retorna a categoria de um item considerando a variável de nível setada na
        instanciação do objeto CatalogoItens:
            nível 0: categoria entre 10 valores
            nível 1: sub-categoria entre 30 valores
            nível 2: subsub-categoria entre 82 valores
        Args:
            item_id (int): identificador do item

        Returns:
            int: valor da categoria, nível 0 [0-9], nível 1 [0-29], nível 2 [0-81].
        """
        self.atualiza_itens_item_id(item_id)
        return self.d_itens[item_id].categoria(self.nivel)

    def get_categoria_nivel(self, item_id: int, nivel: int) -> int:
        """Este método retorna a categoria de um item considerando o nível como entrada:
            nível 0: categoria entre 10 valores
            nível 1: sub-categoria entre 30 valores
            nível 2: subsub-categoria entre 82 valores
        Args:
            item_id (int): identificador do item

        Returns:
            int: valor da categoria, nível 0 [0-9], nível 1 [0-29], nível 2 [0-81].
        """
        self.atualiza_itens_item_id(item_id)
        return self.d_itens[item_id].categoria(nivel)

    def get_itens_janela_tempo(self, ts_min: int, ts_max: int) -> Iterator[int]:
        """Este método retorna os ids dos itens dentro de uma janela de tempo

        Args:
            ts_min (int): menor valor de tempo da janela, limite mínimo
            ts_max (int): maior valor de tempo da janela, limite máximo

        Yields:
            int: a cada iteração será retornado um id de item dentro da janela de tempo,
            seguindo a ordem criação dos itens na memória.
        """
        # usando generator expression
        return (
            item_id
            for item_id, item in self.d_itens.items()
            if ts_min <= item.ts_criacao <= ts_max
        )

    def get_top_itens_recentes(
        self, n: int = 10, ts_max: Optional[int] = None
    ) -> List[int]:
        """Retorna os N itens mais recentes, filtrando por ts_max se fornecido."""
        top_itens = []

        for item_id in self.pilha_itens_id:
            ts = self.get_ts_criacao(item_id)
            if ts_max is None or ts <= ts_max:
                top_itens.append(item_id)
            if len(top_itens) >= n:
                break

        return top_itens

    def item_e_recente(self, item_alvo: int, ts_min: int) -> bool:
        """Este método é utilizado para verificar se o item alvo é recente

        Args:
            item_alvo (int): id do item alvo
            ts_min (int): timestamp mínimo para considerar um item recente

        Returns:
            bool: retorna se o item é recente ou não
        """
        return self.d_itens[item_alvo].ts_criacao >= ts_min

    def get_itens_categoria(self, id_categoria: int) -> Generator[int, None, None]:
        """Este método retorna todos os itens dentro de uma categoria.

        Args:
            categoria_alvo (int): valor da categoria alvo, do qual deseja-se os itens.
            nível 0: categoria entre 10 valores
            nível 1: sub-categoria entre 30 valores
            nível 2: subsub-categoria entre 82 valores

        Yields:
            int: a cada iteração será retornado um id de item que pertence à mesma categoria,
            seguindo a ordem criação dos itens na memória.
        """
        for item_id, item in self.d_itens.items():
            if item.categoria(nivel=self.nivel) == id_categoria:
                yield item_id

    def set_click(self, item_id: int) -> None:
        """Este método contabiliza o click em um item,
        atualizando os valores por item e o total de clicks.

        Args:
            item_id (int): identificador do item que recebeu o click.
        """
        self.atualiza_itens_item_id(item_id)
        self.n_total_clicks += 1
        self.d_itens[item_id].n_clicks += 1

    def get_clicks(self, item_id: int) -> int:
        """Este método retorna o número de clicks em um item.

        Args:
            item_id (int): identificador do item.

        Returns:
            int: número de clicks.
        """
        self.atualiza_itens_item_id(item_id)
        return self.d_itens[item_id].n_clicks

    def get_all_clicks(self) -> Iterator[Tuple[int, int]]:
        """Este método retorna o número de clicks em todos os itens.

        Returns:
            Iterator[int, int]: expressão geradora que retorna o id e o número de clicks por item.
        """
        for item_id, item in self.d_itens.items():
            yield item_id, item.n_clicks

    def get_freq_rel(self, item_id: int) -> float:
        """Este método retorna a frequencia relativa do número de click em um item,
        relativa ao total de clicks.

        Args:
            item_id (int): identificador do item.

        Returns:
            float: valor da frequência relativa do item.
        """
        self.atualiza_itens_item_id(item_id)
        if self.n_total_clicks == 0:
            return 0.0
        return self.d_itens[item_id].n_clicks / self.n_total_clicks

    def get_log_freq_rel(self, item_id: int) -> float:
        """Este método retorna o log da frequencia relativa de clicks de um item.

        Args:
            item_id (int): identificador do item.

        Returns:
            float: valor do logaritmo natural da frquência relativa do item.
        """
        p_i = self.get_freq_rel(item_id)
        return log(p_i) if p_i > 0 else 0.0

    def get_num_itens(self) -> int:
        """Este método retorna o número de itens carregados na memória.

        Returns:
            int: total de itens carregados.
        """
        return len(self.d_itens)

    def get_itens_min_leituras(self, min_leituras: int):
        """Este método retorna os itens que possuem um número mínimo de leituras.

        Args:
            min_leituras (int): número mínimo de leituras.
        """
        for item_id, item in self.d_itens.items():
            if item.n_clicks >= min_leituras:
                yield item_id

    def get_caracteristicas(
        self, item_id1: int, item_id2: int
    ) -> Tuple[List[int], List[int]]:
        """Este método retorna as características de um item.

        Args:
            item_id (int): identificador do item.

        Returns:
            Tuple[ List[int], List[int] ]: tupla com as características dos itens.
        """
        self.atualiza_itens_item_id(item_id1)
        self.atualiza_itens_item_id(item_id2)
        item1, item2 = self.d_itens[item_id1], self.d_itens[item_id2]

        min_ts, max_ts, t_clicks = (
            self.min_ts_carregado,
            self.max_ts_carregado,
            self.n_total_clicks,
        )

        caract_1 = [
            1,
            1,
            1,
            (item1.ts_criacao - min_ts) / (max_ts - min_ts),
            item1.n_clicks / t_clicks,
        ]
        caract_2 = [
            int(item2.categoria(0) == item1.categoria(0)),
            int(item2.categoria(1) == item1.categoria(1)),
            int(item2.categoria(2) == item1.categoria(2)),
            (item2.ts_criacao - min_ts) / (max_ts - min_ts),
            item2.n_clicks / t_clicks,
        ]
        return caract_1, caract_2

    def similaridade_cosseno(self, item_id1: int, item_id2: int) -> float:
        """Este método retorna a similaridade entre dois itens via cálculo de cosseno.
        A similaridade de cosseno entre dois vetores com valores no domínio [0, 1] [0,1]
        sempre estará no intervalo [0, 1].

        Args:
            item_id1 (int): identificador do primeiro item.
            item_id2 (int): identificador do segundo item.

        Returns:
            float: valor da similaridade entre os itens.
        """
        if item_id1 == item_id2:
            return 1.0

        caract_1, caract_2 = self.get_caracteristicas(item_id1, item_id2)
        # similaridade de cosseno
        numerador = sum(x * y for x, y in zip(caract_1, caract_2))
        denominador = (sum(x**2 for x in caract_1) * sum(x**2 for x in caract_2)) ** 0.5
        return numerador / denominador if denominador else 0.0

    def similaridade_euclidiana(self, item_id1: int, item_id2: int) -> float:
        """Este método retorna a similaridade entre dois itens. via cálculo de euclidiana
        A similaridade Euclidiana para vetores em [0, 1], após aplicada a normalização, estará
        sempre no intervalo [0, 1].

        Args:
            item_id1 (int): identificador do primeiro item.
            item_id2 (int): identificador do segundo item.

        Returns:
            float: valor da similaridade entre os itens.
        """
        if item_id1 == item_id2:
            return 1.0
        caract_1, caract_2 = self.get_caracteristicas(item_id1, item_id2)
        # distância euclidiana
        dist = sum((x - y) ** 2 for x, y in zip(caract_1, caract_2)) ** 0.5
        norma = len(caract_1) ** 0.5  # normalização para valores ficarem entre 0 e 1
        return 1.0 - (dist / norma)

    def similaridade_jaccard(self, item_id1: int, item_id2: int) -> float:
        """Este método retorna a similaridade entre dois itens via cálculo de jaccard.
        A similaridade de Jaccard para vetores em [0, 1] estará sempre no intervalo [0, 1].

        Args:
            item_id1 (int): identificador do primeiro item.
            item_id2 (int): identificador do segundo item.

        Returns:
            float: valor da similaridade entre os itens.
        """
        if item_id1 == item_id2:
            return 1.0
        caract_1, caract_2 = self.get_caracteristicas(item_id1, item_id2)
        # similaridade de Jaccard
        intersecao = sum(1 for x, y in zip(caract_1, caract_2) if x == y)
        uniao = len(caract_1)
        return intersecao / uniao

    def similaridade_manhattan(self, item_id1: int, item_id2: int) -> float:
        """Este método retorna a similaridade entre dois itens via cálculo de manhattan (L1).
        A similaridade baseada em Manhattan para vetores em [0, 1], após aplicada a
        normalização, estará sempre no intervalo [0, 1].

        Args:
            item_id1 (int): identificador do primeiro item.
            item_id2 (int): identificador do segundo item.

        Returns:
            float: valor da similaridade entre os itens.
        """
        if item_id1 == item_id2:
            return 1.0
        caract_1, caract_2 = self.get_caracteristicas(item_id1, item_id2)
        # distância de Manhattan
        dist = sum(abs(x - y) for x, y in zip(caract_1, caract_2))
        norma = len(caract_1)  # normalização para valores ficarem entre 0 e 1
        return 1.0 - (dist / norma)

    """
Análise de Complexidade das métricas de similaridade:
    - Jaccard:
        Apenas um loop sobre os vetores de características (5 elementos), contando valores iguais.
        O(n), mas com menos operações por elemento.
        Mais eficiente porque não envolve multiplicações ou raízes quadradas.
        
    - Manhattan:
        Um loop somando diferenças absolutas, depois uma divisão.
        O(n), mas com operações adicionais.
    
    - Euclidiana:
        Um loop somando diferenças ao quadrado, depois uma raiz quadrada.
        O(n), mas com custo maior devido à raiz quadrada.

    - Cosseno:
        Três loops separados:
        Produto escalar (soma de multiplicações).
        Soma dos quadrados.
        Raiz quadrada.
        O(n), mas com mais cálculos por iteração.
        Provavelmente a mais lenta entre as quatro.
    
    **Conclusão:**
        Jaccard → Mais rápida, pois só faz comparações e contagens.
        Manhattan → Segunda mais rápida, pois só usa somas e divisões.
        Euclidiana → Terceira, por usar quadrados e raiz.
        Cosseno → Mais lenta, devido a multiplicações extras e divisão final.
    """

    def set_recomendacoes(self, chave: int, recs: List[int], ts: int) -> None:
        """Este método contabiliza a recomendação de um item.

        Args:
            chave (int): chave de recomendação.
            recs (List[int]): lista de ids dos itens recomendados.
        """
        n_recs = self.n_recs_by[chave]
        for i, item_id in enumerate(recs):
            self.atualiza_itens_item_id(item_id)
            if chave not in self.d_itens[item_id].recs_by:
                self.d_itens[item_id].recs_by[chave] = [0] * n_recs
            # try
            self.d_itens[item_id].recs_by[chave][i] += 1
            # except IndexError:
            #     print(
            #         "ERRO DE ÍNDICE:",
            #         f"item_id:{item_id} **{item_id in self.d_itens}** ",
            #         f"chave:{chave} **{chave in self.d_itens[item_id].recs_by}**",
            #         f"i:{i} **{i < n_recs}**\n",
            #     )

    def get_recs(self, chave: int) -> Generator[Tuple[int, List[int]], None, None]:
        """Este método retorna os itens recomendados pela chave do sistema de recomendação
        e as contagem de vezes.

        Args:
            chave (int): chave de recomendação.

        Returns:
            Generator[Tuple[int, List[int]], None, None]: expressão geradora que retorna o id do item
            e a lista de contagem de recomendações por posição.
        """
        for item_id, item in self.d_itens.items():
            if chave in item.recs_by:
                yield item_id, item.recs_by[chave]

    def get_total_recs(self, chave: int) -> List[int]:
        """Este método retorna o número total de recomendações feitas por um sistema de recomendação por posição.

        Args:
            chave (int): chave de recomendação.

        Returns:
            List[int]: total de recomendações feitas por posição. Caso o SR recomende 5 itens,
            o retorno será uma lista com 5 valores (k entre 0 a 5), onde cada valor representa
            quantas vezes o SR recomendou uma lista com pelo menos k itens.
        """
        n_recs = self.n_recs_by[chave]
        total_recs = [0 for _ in range(n_recs)]
        for item in self.d_itens.values():
            if chave in item.recs_by:
                total_recs = [x + y for x, y in zip(total_recs, item.recs_by[chave])]
        return total_recs

    def limpar_recomendacoes(self) -> None:
        """Este método limpa a contagem de recomendações de todos os itens."""
        for item in self.d_itens.values():
            item.recs_by.clear()


def get_nivel(num_max_cat: int) -> int:
    """
    Este método retorna o nível de categorização de acordo com o número máximo de categorias.

    Args:
        num_max_cat (int): número máximo de categorias.

    Returns:
        int: indica o nível de categorização.
    """
    if num_max_cat == N_CATEG_AJUSTADAS:
        return 0
    if num_max_cat == N_CATEG_SEMI_AJUS:
        return 1
    if num_max_cat == N_CATEG_ORIGINAIS:
        return 2
    raise ValueError(f"ERRO DE NIVEL DAS CATEGORIAS [GET_NIVEL] {num_max_cat}")
