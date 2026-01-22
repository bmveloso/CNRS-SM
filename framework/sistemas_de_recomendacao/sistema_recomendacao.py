#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe dos Sistemas de Recomendação."""

from collections import Counter
from typing import Callable, Generator, Iterable, List, Optional, Tuple, Union, Dict
from abc import abstractmethod
from random import Random
from auxiliares.acesso import Acesso
from auxiliares.constantes import N_REC_JOA
from auxiliares.contexto_teste import ContextoTeste
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.funcoes_uteis import arrendondamento, div_safe
from auxiliares.hdf5 import load_hdf5_iterator
from auxiliares.memoria_recomendacao import MemoriaRecomendacao
from modelos_estocasticos.modelo_estocastico import ModeloEstocastico


class SistemaRecomendacao:
    """Classe PAI dos objetos SistemasRecomendacao que define o protótipo dos
    principais métodos que os sistemas de recomendação devem ter e implementa
    os métodos gerais que serão utilizados por todos. Um sistema de recomendação
    deve ter sua própria inicialização __init__, ser capaz de acumular dados,
    ajustar os modelos, se personalizar para um usuário e recomendar lista de
    itens ao usuário alvo.
    """

    n_chave_hash = [0]
    # usando o 1º valor de uma lista, pois assim todos os objetos referenciam a mesma variável,
    # se usar um tipo não-mutável, ele vira uma variável por instancia
    # Valores recomendados: recomendação de 4 itens, top máximo de 200 itens
    # valor 4 para num_rec igual no jornal original
    # No primeiro dia já temos mais de 200K itens o valor 200 é menos de 1ppm (0,1%)

    def __init__(
        self,
        nome: str,
        alias: str,
        n_recs: int = N_REC_JOA,
        n_tops: int = N_REC_JOA,
        aleatorio: bool = False,
        rec_alvo: bool = False,
        p_especs: str = "-",
    ) -> None:
        """Método construtor da classe SistemaRecomendacao

        Args:
            nome (str): nome do sistema de recomendação.
                o nome deve ser uma string no formato: 'abordagem_sr;nivel_1;nivel_2;nivel_3'
            alias (str): codigo único do sistema de recomendação que será impresso nos resultados
            n_recs (int): número de itens para recomendar
            n_tops (int): número de itens para manter na memória de top-itens
            aleatório (bool): usar aleatoriedade nas recomendações?
            rec_alvo (bool, optional): permitir que as listas de recomendação retornem
                com o item alvo nelas se ele dentro dos tops? Defaults to False
            p_especs (str, optional): descrição dos parâmetros específicos das classes filhos.
        """
        self.chave = self.n_chave_hash[0]
        self.n_chave_hash[0] += 1
        assert nome.count(";") == 3, (
            "Nome do sistema de recomendação inválido."
            " siga o padrão: 'abordagem_sr;nivel_1;nivel_2;nivel_3'"
        )
        self.nome = nome
        self.alias = alias

        inc = 0 if rec_alvo else 1
        self.n_recs = n_recs + inc
        self.n_tops = n_tops + inc
        self.rec_alvo = rec_alvo

        self.top_itens: List[int] = []
        self.aleatorio = aleatorio
        self.p_especs = p_especs

        if aleatorio:
            self.random = Random()
            self.random.seed(1)
        else:
            self.random = None

        self.tempo_recomendacao: List[float] = [0, 0.0]
        self.tempo_ajuste: List[float] = [0, 0.0]
        self.tempo_acumulo: List[float] = [0, 0.0]
        self.memoria_l_rec = MemoriaRecomendacao(-1, -1, -1, [])
        self.batch_recs: Dict[Tuple[int, int, int, int], List[int]] = {}
        self.recs_iterator = None

    def __str__(self) -> str:
        """Este método retorna a descrição do sistema de recomendação

        Returns:
            str: a descrição do sistema de recomendação
        """
        return self.get_atribs(long=True)

    def caso(self, valor=4) -> str:
        """Este método retorna o caso de uso do sistema de recomendação"""
        casos = {
            0: "usuário novo e item novo",
            1: "usuário novo e item antigo",
            2: "usuário antigo e item novo",
            3: "usuário antigo e item antigo",
        }
        return casos.get(valor, "sem caso definido")

    @abstractmethod
    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        """Este método deve ir acumulando os dados de acessos em memória,
        contabilizando os dados necessários para o sistema de recomendação

        Args:
            acesso (Acesso): informações do acesso (usuário, item, ts)
            ctxto_u (ContextoUsuario): informações do contexto do usuário
        """

    @abstractmethod
    def ajustar(self, tempo_corrente: int, ctxt_test: ContextoTeste) -> None:
        """Este método deve ajustar o modelo geral, sendo executada
        antes dos experimentos e dados de um usuário

        Args:
            tempo_corrente (int): valor do tempo em segundos.
            ctxt_test (ContextoTeste): informações do contexto do teste
        """

    @abstractmethod
    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        """
        Este método deve retornar uma lista de recomendação a partir dos dados de entrada.
        A lista de recomendação retornada deve estar ordenada segundo algum critério,
        onde o mais verossímil fique na primeiro posição e o menos verossímil na última posição.

        Para evitar recálculos, utilizar decorator @pre_processor_recs, especialmente
        nos usos em testes com sistemas híbridos

        Args:
            acesso (Acesso): informações do acesso (usuário, item, ts)
            ctxto_u (ContextoUsuario): informações do contexto do usuário
        Returns:
            List[int] : lista de recomendação
        """

    def start_recs(
        self, acesso: Acesso, ctxto_u: ContextoUsuario
    ) -> Generator[int, None, None]:
        """Este método deve ser chamado antes de iniciar a recomendação para um usuário. Ele deve
        retornar um generator das recomendações geradas pelo rank do sistema de recomendação.
        Após a chamada deste método, o sistema de recomendação deve estar pronto para gerar
        recomendações para o usuário. Use o método next(generator) para obter as recomendações.
        Na implementação geral este método chamará o método recomendar e retornar até n_tops itens.
        Para evitar erros, este método deve ser reimplementado nas classes filhas.

        Args:
            acesso (Acesso): informações do acesso (usuário, item, ts, categoria)
            ctxto_u (ContextoUsuario): informações do contexto do usuário

        Returns:
            Generator[int, None, None]: generator dos ids dos itens do rank de recomendação gerada
        """
        if not hasattr(self, "_avisou_start_recs"):
            # Só avisa se a implementação estiver sendo chamada diretamente da superclasse
            if self.__class__.start_recs is SistemaRecomendacao.start_recs:
                print(
                    f"[AVISO] o start_recs do <{self.__class__.__name__}>"
                    f" foi usado pela instância <{self.nome}>"
                )
            self._avisou_start_recs = True # pylint: disable=attribute-defined-outside-init

        yield from self.recomendar(acesso, ctxto_u)

    def reset_chave(self, nova_chave: int) -> None:
        """Este método reseta a chave-única de cada Sistema de Recomendação

        Args:
            nova_chave (int): valor da nova chave
        """
        self.chave = nova_chave
        self.n_chave_hash[0] = nova_chave + 1

    def get_chave(self) -> int:
        """Este método retorna a chave-única de cada Sistema de Recomendação

        Returns:
            int: chave do sistema de recomendação
        """
        return self.chave

    def get_atribs(self, short=False, long=False) -> str:
        """Este método retorna os atributos do sistema de recomendação em formato string

        Returns:
            str: atributos do sistema
        """
        n_recs = self.get_num_recs_avaliar()
        n_top_itens = self.get_num_top_avaliar()
        if long:
            return (
                f"{self.nome.replace(';',' ').strip().upper()}: n_recs={n_recs}, "
                f"n_tops={n_top_itens}, aleat={str(self.aleatorio)[0]}, "
                f"rec_alvo={str(self.rec_alvo)[0]}, p_especs={self.p_especs};"
            )
        if short:
            return (
                f"{self.nome.replace(';',' ')}"
                # f"({n_recs}, {n_top_itens}, {str(self.aleatorio)[0]}, {str(self.rec_alvo)[0]},
                # ...)"
                # f"{self.p_especs})"
            )
        return (
            f"{self.nome};{n_recs};{n_top_itens};{self.aleatorio};"
            f"{self.rec_alvo};{self.p_especs}"
        )

    def escolha_aleatoria(
        self,
        populacao: Iterable[int],
        ordenacao: Union[Callable[[int], int], None],
        n_recs: Optional[int] = None,
    ) -> List[int]:
        """Este método deve ser utilizado para escolhas aleatórias de itens dentro de uma
        lista de opções (população). Ao final será utilizado a chaves_ordenação para ordenar
        os itens sorteados aleatoriamente.

        Args:
            populacao (List|Any): A lista de itens iniciais, ou um estrutura que contenhas os itens
            ordenacao (callable|list): A função de ordenação ou lista com as frequencias
            n_recs (Optional[int], optional): O numero de itens que devem ser retornados.
                Default to None.

        Returns:
            List[int]: A lista de recomendação, que foi sorteada e ordenada.

        """
        if n_recs is None:
            n_recs = self.n_recs
        populacao = list(populacao)
        tam_pop = len(populacao)
        if tam_pop <= n_recs:
            return populacao

        if not self.random:
            self.random = Random()
            self.random.seed(1)

        indexes = self.random.sample(range(tam_pop), n_recs)
        l_recs = [populacao[i] for i in indexes]
        l_recs = sorted(l_recs, key=ordenacao, reverse=True)
        return l_recs

    def pos_proces_l_rec(self, item_alvo: int, l_recs: List[int]) -> List[int]:
        """
        Este método é um pós processamente da lista de recomendação que filtra o item alvo da lista
        de recomendação se a flag rec_alvo não esteja ativada (= False) ou remove o último elemento
        da lista, quando não há o item alvo mas a lista foi gerada com um item a mais.

        Args:
            item_alvo (int): id do item alvo a se remover
            l_recs (List[int]): lista de recomendação gerada.

        Returns:
            List[int]: Lista de recomendação sem dados em excesso.
        """
        if not l_recs:
            return l_recs

        if not self.rec_alvo and item_alvo in l_recs:
            l_recs.remove(item_alvo)

        return l_recs[: self.get_num_recs_avaliar()]

    #
    def get_num_recs_avaliar(self) -> int:
        """Este método retorna o número de recomendações que devem ser avaliadas.
        Evite acessar o valor do atributo n_recs diretamente, pois ele pode ser alterado.
        Utilizar sempre esse método para acessar o valor correto.

        Returns:
            int: número de recomendações que devem ser retornadas para avaliação
        """
        if self.rec_alvo:
            return self.n_recs
        return self.n_recs - 1

    #
    def get_num_top_avaliar(self) -> int:
        """Este método retorna o número de top-itens que devem ser avaliados.
        Evite acessar o valor do atributo n_top_itens diretamente, pois ele pode ser alterado.
        Utilizar sempre esse método para acessar o valor correto.

        Returns:
            int: número de top-itens que devem ser retornados para avaliação
        """
        if self.rec_alvo:
            return self.n_tops
        return self.n_tops - 1

    #
    def _print_l_recs(
        self,
        l_recs: List[int],
        func_relevancia: Callable[[int], int],
        nome_relevancia: str = "POPULARIDADE",
    ) -> None:
        """USAR ESSE MÉTODO PARA VERIFICAR A ORDENAÇÃO DAS RECOMENDAÇÕES
        E PARA COMPARAR OS VALORES ENTRE VARIAS IMPLEMENTAÇÕES
        """
        print(f"RANK\t\tID ITEM\t\tRELEVANCIA({nome_relevancia})")
        for i, item in enumerate(l_recs, start=1):
            print(f"{i}\t\t{item}\t\t{func_relevancia(item)})")

    def add_tempo_acumulo(self, valor: float) -> None:
        """Este método adiciona o tempo de acumulo ao sistema de recomendação

        Args:
            valor (float): valor de tempo (ms) que deve ser adicionado.
        """
        self.tempo_acumulo[0] += 1
        self.tempo_acumulo[1] += valor

    def add_tempo_ajuste(self, valor: float) -> None:
        """Este método adiciona o tempo de ajuste ao sistema de recomendação

        Args:
            valor (float): valor de tempo (ms) que deve ser adicionado.
        """
        self.tempo_ajuste[0] += 1
        self.tempo_ajuste[1] += valor

    def add_tempo_recomendacao(self, valor: float) -> None:
        """Este método adiciona o tempo de recomendação ao sistema de recomendação

        Args:
            valor (float): valor de tempo (ms) que deve ser adicionado.
        """
        self.tempo_recomendacao[0] += 1
        self.tempo_recomendacao[1] += valor

    def resumo_tempos(self) -> str:
        """Este método retorna um resumo dos tempos de execução do sistema de recomendação

        Returns:
            str: resumo dos tempos de acumulo, ajuste e recomendação
        """
        s_t_acu = self.tempo_acumulo
        s_t_aju = self.tempo_ajuste
        s_t_rec = self.tempo_recomendacao

        m_acu = arrendondamento(div_safe(s_t_acu[1], s_t_acu[0]))
        m_aju = arrendondamento(div_safe(s_t_aju[1], s_t_aju[0]))
        m_rec = arrendondamento(div_safe(s_t_rec[1], s_t_rec[0]))
        return (
            f"{arrendondamento(s_t_acu[1])};{s_t_acu[0]};{m_acu};"
            f"{arrendondamento(s_t_aju[1])};{s_t_aju[0]};{m_aju};"
            f"{arrendondamento(s_t_rec[1])};{s_t_rec[0]};{m_rec}"
        )

    def limpar_tempos(self) -> None:
        """Este método limpa os tempos de execução do sistema de recomendação"""
        self.tempo_acumulo = [0, 0.0]
        self.tempo_ajuste = [0, 0.0]
        self.tempo_recomendacao = [0, 0.0]

    def salvar_recomendacoes(self, acesso: Acesso, recs: List[int]) -> None:
        """Este método salva as recomendações geradas pelo sistema de recomendação"""
        self.batch_recs[acesso.get_tripla_plus()] = recs

    def get_batch_recs(self):
        """Este método retorna o batch de recomendações salvo"""
        return self.batch_recs

    def ajustar_iterator_recs(self, ctxt_test: ContextoTeste):
        """Este método ajusta o iterator de recomendações do sistema de recomendação que rodaram"""
        arq_log_hdf5 = ctxt_test.hdf5_filename  # se não tiver o arquivo, vai crashar
        experimento = ctxt_test.nome_experimento
        folds = [ctxt_test.fold_atual]
        try:
            self.recs_iterator = load_hdf5_iterator(
                arq_log_hdf5, experimento, folds, self.alias
            )
        # pylint: disable-next=broad-exception-caught
        except Exception as e:
            print(
                "Erro ao carregar iterator das recs, o arquivo"
                f" {arq_log_hdf5} existe? {e}"
            )

    def recomendar_por_iterator(self, acesso: Acesso) -> List[int]:
        """Este método retorna as recomendações geradas pelo iterator de recomendações"""
        if self.recs_iterator is None:
            return []
        try:
            (_, acesso_t, lista_recs) = next(self.recs_iterator)
        except StopIteration:  # Gerador chegou ao fim
            self.recs_iterator = None
            return []

        assert acesso.get_tripla_plus() == acesso_t, (
            f"Erro: A tripla de acesso {acesso.get_tripla_plus()} "
            f"não é igual a tripla do iterator {acesso_t}"
        )

        return lista_recs

    def get_sugestoes(
        self,
        modelo: ModeloEstocastico,
        modo_sugestoes: int,
        sessao: List[int],
    ) -> Dict[int, int]:
        """Método que retorna as sugestões de categorias dado o histórico e o instante

        Args:
            modelo (ModeloEstocastico): o modelo estocástico a ser utilizado
            modo_sugestoes (int): o modo como o modelo deve sugerir as categorias, valores:
                0=> a categoria mais verossimel, 1=> seguindo a distribução de probabilidades,
                2=> top-k proporcional as grandeza das probabilidades.
            sessao (List[int]): o historico de acessos da sessão atual

        Returns:
            List[int]: lista de sugestões de categorias
        """
        n_sug: int = self.get_num_recs_avaliar()
        probs = modelo.get_probabilidades(sessao)

        # MODO 1: sugestões aleatórias sequindo a distribuição de probabilidade
        if modo_sugestoes == 1:
            categorias = modelo.categorias
            if not self.random:
                self.random = Random()
                self.random.seed(1)
            sugestoes = self.random.choices(categorias, weights=probs, k=n_sug)
            return dict(Counter(sugestoes))

        # MODO 2: sugestões baseadas nas top-k categorias mais prováveis
        if modo_sugestoes == 2:
            decremento = 1.0 / n_sug
            sugestoes = []
            probs_copy = probs.copy()
            for _ in range(n_sug):
                top_categoria = probs_copy.index(max(probs_copy))
                sugestoes.append(top_categoria)
                probs_copy[top_categoria] -= decremento
            return dict(Counter(sugestoes))

        # MODO 0 (default): sugestões baseadas na categoria mais provável
        top_categoria = probs.index(max(probs))
        return {top_categoria: n_sug}


def iterator_chaves(sis_recs: List[SistemaRecomendacao]) -> Generator[int, None, None]:
    """Este método retorna um iterator com as chaves dos sistemas de recomendação

    Args:
        sis_recs (List[SistemaRecomendacao]): lista de sistemas de recomendação

    Yields:
        Generator[int, None, None]: chave do sistema de recomendação
    """
    for sis_rec in sis_recs:
        yield sis_rec.get_chave()
