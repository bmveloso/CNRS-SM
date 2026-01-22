#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe abstrata dos Modelos Estocasticos"""

from typing import List
from abc import abstractmethod, ABC
import os
from auxiliares.contexto_teste import ContextoTeste


class ModeloEstocastico(ABC):
    """Classe PAI dos Modelos Estocásticos que define o protótipo de um modelo estocástico"""

    def __init__(
        self,
        nome: str,
        sigla: str,
        qtd_instantes: int,
    ) -> None:
        """método que inicializa os atributos da classe modelo estocastico

        Args:
            nome (str): None do modelo estocastico
            sigla (str): acronimo do modelo estocastico
            qtd_instantes (int): número máximo de instante para gerar modelos
        """

        self.qtd_instantes = qtd_instantes
        self.instantes = list(range(qtd_instantes))

        qtd_categorias = ContextoTeste.get_instance().get_qtd_categorias()
        self.qtd_categorias = qtd_categorias
        self.categorias = list(range(qtd_categorias))

        self.nome = f"{nome} {qtd_categorias} categorias"
        self.sigla = f"{sigla}_C{qtd_categorias}"

        self.m_contagens: List[List[List[int]]] = None  # type: ignore
        self.m_probabilidades: List[List[List[float]]] = None  # type: ignore

    def iniciar_matrizes(self, valor_inicial: int = 1) -> None:
        """Método que inicializa os atributos principais do modelo estocástico: as matrizes de
        contabilidade e de probabilidade; Esta é uma implementação geral que deve ser sobrescrito
        pelo modelo que necessita de matrizes diferentes

        Args:
            valor_inicial (int): valor para inicializar cada celula da matriz de contagens.
            Default to 1.
        """
        categorias = self.categorias
        get_num_params = self.get_num_params
        matriz_contagens: List[List[List[int]]] = []
        matriz_probabilidades: List[List[List[float]]] = []

        mc_append = matriz_contagens.append
        mp_append = matriz_probabilidades.append
        for i in self.instantes:
            mc_append([])
            mp_append([])
            mc_append_2 = matriz_contagens[i].append
            mp_append_2 = matriz_probabilidades[i].append
            for p in range(get_num_params(i)):
                mc_append_2([])
                mp_append_2([])
                mc_append_3 = matriz_contagens[i][p].append
                mp_append_3 = matriz_probabilidades[i][p].append
                for _ in categorias:
                    mc_append_3(valor_inicial)
                    mp_append_3(0)

        self.m_contagens = matriz_contagens
        self.m_probabilidades = matriz_probabilidades

    @abstractmethod
    def get_num_params(self, instante: int) -> int:
        """método que retorna a quantidade máxima de parâmetro pelo numero de categorias e pelo
        instante avaliado; Este método deve ser especifico de cada modelo
        """

    @abstractmethod
    def get_graus_liberdade(self) -> int:
        """Método que retorna o número de graus de liberdade do modelo
        Return:
            int: número de graus de liberdade
        """

    @abstractmethod
    def get_parametro(self, sessao: List[int], categoria_alvo: int) -> int:
        """Método que retorna o valor do parâmetro dado a sequência de categorias no histórico e a
        categoria alvo; Este método deve ser especifico de cada modelo

        Args:
            sessao (List[int]): a sequência de categorias no histórico + item atual
            categoria_alvo (int): a categoria alvo
        """

    def count_acesso(self, historico: List[int], instante: int, categoria: int) -> None:
        """Método contabiliza o acesso a uma categoria em um determinado instante dado o historico.

        Args:
            historico (List[int]): a sequência de categorias no histórico
            instante (int): o instante de tempo que se deseja avaliar
            categoria (int): a categoria alvo
        """
        p = self.get_parametro(historico, categoria)
        if instante >= self.qtd_instantes:
            instante = self.qtd_instantes - 1
        self.m_contagens[instante][p][categoria] += 1

    def fit(self) -> None:
        """Método que estima as probabilidades para a matriz de probabilidades, dado os valores
        acumulados na funcao count e dos parametros extras passados.
        """
        categorias = self.categorias
        get_num_params = self.get_num_params
        m_probs = self.m_probabilidades
        m_conts = self.m_contagens
        n_categorias = self.qtd_categorias

        for i in self.instantes:
            for p in range(get_num_params(i)):
                den = float(sum(m_conts[i][p]))
                if den > 0:
                    m_probs[i][p] = [m_conts[i][p][c] / den for c in categorias]
                else:
                    m_probs[i][p] = [1.0 / n_categorias] * n_categorias

    def get_probabilidade(self, instante: int, parametro: int, categoria: int) -> float:
        """Método que retorna a probabilidade da proxima categoria dado o instante e o parametro,
        lembre-se de usar o método get_parametro para calcular corretamente o valor do parametro
        Está é uma implementação geral.

        Args:
            instante (int): o instante de tempo que se deseja avaliar
            parametro (int): o parametro relativo a sessão de histórico
            categoria (int): a categoria alvo

        Returns:
            float: valor de probabilidade
        """
        if instante >= self.qtd_instantes:
            instante = self.qtd_instantes - 1
        return self.m_probabilidades[instante][parametro][categoria]

    def get_contagens(self, instante: int, parametro: int, categoria: int) -> int:
        """Método que retorna a contagem de dados no instante, categoria e parametro

        Args:
            instante (int): o instante de tempo que se deseja avaliar
            parametro (int): o parametro relativo a sessão de histórico
            categoria (int): a categoria alvo

        Returns:
            int: a contagem de caso
        """
        if instante >= self.qtd_instantes:
            instante = self.qtd_instantes - 1
        return self.m_contagens[instante][parametro][categoria]

    def get_probabilidades(self, sessao: List[int]) -> List[float]:
        """Método que retorna as probabilidades em dado instante para todas as possiveis categorias
        Se a probabilidade estimada necessitar ser normalizada, esse eh o momento
        esse método deve ser devidamente preenchido a cada modelo

        Args:
            sessao (List[int]): a sequência de categorias no histórico + item atual
        Returns:
            List[float]: lista de probabilidades
        """
        probabilidades = []
        append_prob = probabilidades.append
        get_parametro = self.get_parametro
        get_prob = self.get_probabilidade
        instante = len(sessao)

        for c in self.categorias:
            p = get_parametro(sessao, c)
            append_prob(get_prob(instante, p, c))
        return probabilidades

    def carregar_modelo(self, base_dados: str, particao: int) -> int:
        """Método que carrega os valores do atributo principal dos modelos estocasticos:
        a matriz de contagens; Para que a matriz de probabilidades seja calculada, é necessário
        chamar o método fit

        Args:
            base_dados (str): nome da base de dados
            particao (int): partição de dados

        """
        self.iniciar_matrizes(0)
        categorias = self.categorias
        m_contagens = self.m_contagens
        diretorio = (
            f"./baseDados{base_dados}" f"/particao{particao}" f"/modelo{self.nome}/"
        )
        if not os.path.isdir(diretorio):
            return -1
        num_params = self.get_num_params
        for i in self.instantes:
            nome_arquivo = f"{diretorio}instante{(i+1)}.csv"
            with open(nome_arquivo, "r", encoding="utf-8") as arq:
                readline = arq.readline
                for p in range(num_params(i)):
                    linha = readline()
                    assert len(linha) > 0
                    dados_linha = linha.replace("\n", "").split(";")
                    assert len(dados_linha) == len(categorias)
                    for c in categorias:
                        m_contagens[i][p][c] = int(dados_linha[p])
        return 1

    def salvar_modelo(self, bd: str, particao: int, prefixo: str) -> None:
        """Método que salva os valores do atributo principal dos modelos a matriz de probabilidades

        Args:
            bd (str): nome da base de dados
            particao (int): a partição de dados
        """
        categorias = self.categorias
        num_params = self.get_num_params
        m_contagens = self.m_contagens
        diretorio = f"./matrizes/{bd}/particao{particao}/modelo_{prefixo}_{self.sigla}/"
        if not os.path.isdir(diretorio):
            os.makedirs(diretorio)
        for i in self.instantes:
            # Salva a matriz de contagens
            nome_arquivo_cont = f"{diretorio}cont_instante{(i+1)}.csv"
            with open(nome_arquivo_cont, "w", encoding="utf-8") as arq:
                write = arq.write
                for p in range(num_params(i)):
                    linha = repr(m_contagens[i][p][0])
                    for c in categorias[1:]:
                        linha += ";" + repr(m_contagens[i][p][c])
                    write(linha + "\n")
            # Salva a matriz de probabilidades
            nome_arquivo_prob = f"{diretorio}prob_instante{(i+1)}.csv"
            with open(nome_arquivo_prob, "w", encoding="utf-8") as arq:
                write = arq.write
                for p in range(num_params(i)):
                    linha = repr(self.m_probabilidades[i][p][0])
                    for c in categorias[1:]:
                        linha += ";" + repr(self.m_probabilidades[i][p][c])
                    write(linha + "\n")
