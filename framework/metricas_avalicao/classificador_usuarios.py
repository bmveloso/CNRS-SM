#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define as classes de objetos: classificadores de usuários"""

from abc import abstractmethod
from typing import Dict, List
from auxiliares.acesso import Acesso
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_uteis import div_safe
from auxiliares.my_decorators import cache_classificador


class ClassificadorUsuarios:
    """Classe principal que classifica usuários segundo a alguns critérios"""

    def __init__(
        self,
        nome: str,
        criterio: str
    ) -> None:
        self.nome = nome
        self.criterio = criterio
        self.l_class = self.classificacao()
        self.n_class = len(self.l_class)
        # cache para evitar recálculo das classificações, principalmente para os classificadores
        # que utilizam memória dos acessos
        self.cache = None

    def __str__(self) -> str:
        return f"[{self.nome} 0-{self.get_max()}] {self.criterio}"

    def get_n_class(self) -> int:
        """
        Este método retorna a quantidade de classes do classificador.

        Returns:
            int: número total de classes.
        """
        return self.n_class

    def get_max(self) -> int:
        """
        Este método retorna o valor máximo que o classificador pode retornar.

        Returns:
            int: valor máximo que o classificador pode retornar.
        """
        return self.n_class - 1

    def get_min(self) -> int:
        """
        Este método retorna o valor mínimo que o classificador pode retornar.

        Returns:
            int: valor mínimo que o classificador pode retornar.
        """
        return 0

    @abstractmethod
    def classificacao(self) -> List[str]:
        """
        Este método retorna a lista de classificações do classificador.

        Returns:
            List[str]: lista de classificações do classificador.
        """

    @abstractmethod
    def classificar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> int:
        """
        Este método classifica o usuário segundo o classificador.

        Args:
            acesso (Acesso): acesso atual do usuário.
            ctxto_u (ContextoUsuario): contexto do usuário.

        Returns:
            int: classe do usuário segundo o classificador.
        """

    def contexto(self, classificao: int) -> str:
        """
        Este método retorna o contexto da classificação.

        Args:
            classificao (int): indice da classificação do usuário.

        Returns:
            str: a nomenclatura da classe.
        """
        if classificao > self.get_max():
            classificao = self.get_max()
        return self.l_class[classificao]


class ClassificadorPorSessao(ClassificadorUsuarios):
    """
    Esta classe classifica os usuários segundo a quantidade de sessões.
    Alias CPS
    """

    def __init__(
        self
    ) -> None:
        super().__init__("CPS", "número de sessões no histórico do usuário")

    def classificacao(self) -> List[str]:
        return [
            "Sem histórico (n_sessao: 1)",
            "Recente (n_sessao: 2 ou 3)",
            "Infrequente (n_sessao: 4 a 6)",
            "Frequente (n_sessao: 7 a 10)",
            "Bem frequente (n_sessao: 11 a 100)",
            "Incomum (n_sessao: 101+)"
        ]

    def classificar(self, acesso: Acesso, ctxto_u: ContextoUsuario):
        valor = ctxto_u.n_sessao
        if valor == 1:
            return 0
        if valor <= 3:
            return 1
        if valor <= 6:
            return 2
        if valor <= 10:
            return 3
        if valor <= 100:
            return 4
        return 5


class ClassificadorNumeroAcessos(ClassificadorUsuarios):
    """
    Esta classe classifica os usuários segundo a quantidade de acessos.
    Alias CNA
    """

    def __init__(
        self
    ) -> None:
        super().__init__("CNA", "número de acessos")

    def classificacao(self) -> List[str]:
        return [
            "Primeiro acesso (n_acesso: 1)",
            "Primeiros acessos (n_acesso: 2 ou 3)",
            "Poucos acessos (n_acesso: 4 a 10)",
            "Alguns acessos (n_acesso: 11 a 100)",
            "Muitos acessos (n_acesso: 101 a 1000)",
            "N. incomum acessos (n_acesso: 1001+)"
        ]

    def classificar(self, acesso: Acesso, ctxto_u: ContextoUsuario):
        valor = ctxto_u.n_acesso
        # Melhorar esses valores
        if valor == 1:
            return 0
        if valor <= 3:
            return 1
        if valor <= 10:
            return 2
        if valor <= 100:
            return 3
        if valor <= 1000:
            return 4
        return 5


class ClassificadorDuracaoMedia(ClassificadorUsuarios):
    """
    Esta classe classifica os usuários segundo o duração média das leituras 
    (tempo entre acessos das notícias).

    Alias CDM
    """

    def __init__(
        self
    ) -> None:
        self.memoria: Dict[int, List[int]] = {}
        self.cache = None
        super().__init__("CDM", "média de duração das leituras")

    def classificacao(self) -> List[str]:
        return [
            "Primeiros acessos (n_acesso_sessão: 1)",
            "Leituras dinâmicas (duração_m: 0 a 3s)",
            "Leituras ultra-rápidas (duração_m: 4 a 10s)",
            "Leituras rápidas (duração_m: 11 a 60s)",
            "Leituras medianas (duração_m: 1 a 5min)",
            "Leituras lentas (duração_m: 5 a 15min)",
            "Leituras ultra-lentas (duração_m: 15min+)"
        ]

    @cache_classificador
    def classificar(self, acesso: Acesso, ctxto_u: ContextoUsuario):
        user_id = acesso.id_usuario
        memoria = self.memoria
        next_ts = ctxto_u.prox_ts

        # caso primeiro acesso ou acessos de sessões unas
        if ctxto_u.n_acesso == 1 or user_id not in memoria:
            if next_ts is not None:
                memoria[user_id] = [next_ts - acesso.ts_corrente, 1]
            return 0

        valor = div_safe(memoria[user_id][0], memoria[user_id][1])
        # casos último acesso da última sessão
        if ctxto_u.n_acesso == ctxto_u.qtd_acessos:
            del memoria[user_id]
        else:
            # caso não seja o último acesso das demais sessões
            if next_ts is not None:
                memoria[user_id][0] += next_ts - acesso.ts_corrente
                memoria[user_id][1] += 1

        # 0-3 segundos
        if valor <= 3:
            return 1
        # 4-10 segundos
        if valor <= 10:
            return 2
        # 11-60 segundos
        if valor <= 60:
            return 3
        # 1m a 5 minutos
        if valor <= 300:
            return 4
        # 5-15 minutos
        if valor <= 900:
            return 5
        # + de 15 minutos
        return 6


class ClassificadorHistoricoGeral(ClassificadorUsuarios):
    """
    Esta classe classifica os usuários segundo o histórico geral de acessos e sessões.
    Alias CHG
    """

    def __init__(
        self
    ) -> None:
        self.memoria: Dict[int, int] = {}
        super().__init__("CHG", "histórico geral de acessos e sessões")

    def classificacao(self) -> List[str]:
        return [
            "Primeiro acesso",
            "Primeira sessão",
            "Media alta de acessos (>100)",
            "Última leitura rápida (<30s)",
            "Acesso normal (*else)"
        ]

    @cache_classificador
    def classificar(self, acesso: Acesso, ctxto_u: ContextoUsuario):
        n_acesso = ctxto_u.n_acesso
        n_sessao = ctxto_u.n_sessao
        ts_corrente = acesso.ts_corrente
        user_id = acesso.id_usuario
        memoria = self.memoria

        def ajuste_memoria():
            if n_acesso == ctxto_u.qtd_acessos:
                if user_id in memoria:
                    del memoria[user_id]
                return
            memoria[user_id] = ts_corrente

        if n_acesso == 1:
            ajuste_memoria()
            return 0
        if n_sessao == 1:
            ajuste_memoria()
            return 1
        if div_safe(n_acesso, n_sessao) > 100:
            ajuste_memoria()
            return 2
        if user_id in memoria and ts_corrente - memoria[user_id] < 30:
            ajuste_memoria()
            return 3
        ajuste_memoria()
        return 4


class ClassificadorUltimaDuracao(ClassificadorUsuarios):
    """
    Esta classe classifica os usuários segundo o duração da última leitura
    Alias CUD
    """

    def __init__(
        self
    ) -> None:
        self.memoria: Dict[int, int] = {}
        super().__init__("CUD", "duração da última leitura")

    def classificacao(self) -> List[str]:
        return [
            "Primeiros acessos (n_acesso_sessão: 1)",
            "Última leitura dinâmica (duração: 0 a 3s)",
            "Última leitura ultra-rápida (duração: 4 a 10s)",
            "Última leitura rápida (duração: 11 a 60s)",
            "Última leitura mediana (duração: 1 a 5min)",
            "Última leitura lenta (duração: 5 a 15min)",
            "Última leitura ultra-lenta (duração: 15min+)"
        ]

    @cache_classificador
    def classificar(self, acesso: Acesso, ctxto_u: ContextoUsuario):
        n_acesso = ctxto_u.n_acesso
        ts_corrente = acesso.ts_corrente
        user_id = acesso.id_usuario
        memoria = self.memoria

        def ajuste_memoria():
            if ctxto_u.prox_ts is None:
                if user_id in memoria:
                    del memoria[user_id]
                return
            memoria[user_id] = ts_corrente

        if n_acesso == 1 or user_id not in memoria:
            ajuste_memoria()
            return 0
        duracao = ts_corrente - memoria[user_id]
        ajuste_memoria()
        # 0-3 segundos
        if duracao <= 3:
            return 1
        # 4-10 segundos
        if duracao <= 10:
            return 2
        # 11-60 segundos
        if duracao <= 60:
            return 3
        # 1m a 5 minutos
        if duracao <= 300:
            return 4
        # 5-15 minutos
        if duracao <= 900:
            return 5
        # + de 15 minutos
        return 6


class ClassificadorOrdemLeitura(ClassificadorUsuarios):
    """
    Esta classe classifica os usuários segundo a ordem da leitura na sessão.
    Alias COL
    """

    def __init__(
        self
    ) -> None:
        self.memoria: Dict[int, List[int]] = {}
        super().__init__("COL", "ordem da leitura na sessão")

    def classificacao(self) -> List[str]:
        return [
            "1ª leitura da sessão",
            "2ª-3ª leitura da sessão",
            "4ª-6ª leitura da sessão",
            "7ª-10ª leitura da sessão",
            "11ª-30ª leitura da sessão",
            "31ª-100ª leitura da sessão",
            "101ª+ leitura da sessão"
        ]

    # esta classe possui memória de acessos, mas está calculando corretamente mesmo sem o cache
    # @cache_classificador
    def classificar(self, acesso: Acesso, ctxto_u: ContextoUsuario):
        n_acesso = ctxto_u.n_acesso
        n_sessao = ctxto_u.n_sessao
        user_id = acesso.id_usuario
        memoria = self.memoria

        def ajuste_memoria():
            # caso primeiro acesso da primeira sessão:
            if user_id not in memoria:
                # sessão atual e número do primeiro acesso da sessão
                memoria[user_id] = [n_sessao, n_acesso]
                return 1  # primeira leitura da sessão
            sessao, primeiro_acesso = memoria[user_id]
            # caso seja a mesma sessão
            if sessao == n_sessao:
                return n_acesso - primeiro_acesso + 1
            # mudou a sessão guardar os valores da nova sessão
            memoria[user_id] = [n_sessao, n_acesso]
            return 1  # primeira leitura da sessão

        valor = ajuste_memoria()
        # limpa a memória caso seja a última leitura da última sessão
        if n_acesso == ctxto_u.qtd_acessos and user_id in memoria:
            del memoria[user_id]

        # Primeira leitura
        if valor == 1:
            return 0
        # Segunda ou terceira leitura
        if valor <= 3:
            return 1
        # Quarta a sexta leitura
        if valor <= 6:
            return 2
        # Sétima a décima leitura
        if valor <= 10:
            return 3
        # 11-30ª leitura
        if valor <= 30:
            return 4
        # 31-100ª leitura
        if valor <= 100:
            return 5
        # 101ª ou mais
        return 6


class ClassificadorMediaLeituras(ClassificadorUsuarios):
    """
    Esta classe classifica os usuários segundo a média do número de leituras por sessão.
    Alias CML
    """

    def __init__(
        self
    ) -> None:
        super().__init__("CML", "número médio de leitura")

    def classificacao(self) -> List[str]:
        return [
            "1 leitura/sessão",
            "2 leituras/sessão",
            "3 leituras/sessão",
            "4-5 leituras/sessão",
            "6-10 leituras/sessão",
            "11-100 leituras/sessão",
            "101+ leituras/sessão"
        ]

    def classificar(self, acesso: Acesso, ctxto_u: ContextoUsuario):
        n_acesso = ctxto_u.n_acesso
        n_sessao = ctxto_u.n_sessao

        valor = int(div_safe(n_acesso, n_sessao))
        # 1 leitura por sessão
        if valor == 1:
            return 0
        # 2 leituras por sessão
        if valor == 2:
            return 1
        # 3 leituras por sessão
        if valor == 3:
            return 2
        # 4 ou 5 leituras por sessão
        if valor <= 5:
            return 3
        # 6 a 10 leituras por sessão
        if valor <= 10:
            return 4
        # 11 a 100 leituras por sessão
        if valor <= 100:
            return 5
        # 101 ou mais
        return 6
