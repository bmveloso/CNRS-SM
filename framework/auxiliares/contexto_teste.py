#! /usr/local/bin/python
# -*- coding: utf-8 -*-
"""Este módulo define a classe ContextoTeste no padrão Singleton"""
from typing import Dict, List
from auxiliares.acesso import Acesso
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import MODO_TESTE, MODO_TREINO, MODO_VALIDACAO
from auxiliares.constantes import (
    N_CATEG_AJUSTADAS,
    N_CATEG_ORIGINAIS,
    N_CATEG_SEMI_AJUS,
)
from auxiliares.funcoes_uteis import data_tempo_agora
from auxiliares.hdf5 import create_hdf5_file, append_to_hdf5
from auxiliares.itens import CatalogoItens
from auxiliares.filtro_acessos import FiltroAcessos


class ContextoTeste:
    """Classe que define o contexto dos fases, que mantem as principais
    informações dos testes e validações sendo executados.
    Implementado com padrão singleton para evitar recriação de objetos.
    """

    _instance = None
    data_hora_inicio = ""

    def __new__(cls, fase: str, params: dict):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls.data_hora_inicio = data_tempo_agora()
        return cls._instance

    def __init__(self, fase: str, params: dict):
        """Método contrutor da classe ContextoTeste.

        Args:
            fase (str): fase do experimento;
            params (dict): dicionário com os parâmetros do experimento.
        """
        self.fase: str = fase

        p_f = params.get(fase, {})
        self.nome_arq_recs: str = p_f.get("arquivo_acessos", "")

        if fase == MODO_TREINO:
            self.fold_atual, self.tempo_reajuste = -1, 0
        else:
            self.fold_atual = p_f.get("fold_inicial", 0)
            self.tempo_reajuste = p_f.get("tempo_reajuste", 0)

        # Adicionar depois dessa verificação os atributos que não deve ser reiniciados
        if getattr(self, "_inicializado", False):
            return
        self.itens: CatalogoItens = params.get("itens")  # type: ignore
        self.nome_experimento: str = params.get("nome_experimento", "")
        self.grupo: str = params.get("grupo", "")
        self.nome_arq_cont: str = params.get("arquivo_conteudo", "")
        self.ajuste_paralelo = params.get("ajuste_paralelo") == "SIM"
        self.num_acessos = {MODO_TREINO: 0, MODO_TESTE: 0, MODO_VALIDACAO: 0}
        self.hist_categ_usuario: Dict[int, List[int]] = {}
        self.nivel_categorias: int = params.get("nivel_categorias", 0)
        self.filtro_acessos: FiltroAcessos = params.get("filtro_acessos")  # type: ignore
        self.hdf5_filename = f"./resultados/recs/recs_por_exp_fold_sr_{self.grupo}.h5"
        # self.total_srs: int = 0

        self._inicializado = True

    @classmethod
    def get_instance(cls):
        """
        Este método retorna a instância única da classe.

        Returns:
            ContextoTeste: a instância atual da classe.
        """
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def inicializar_hdf5(self):
        """Este método cria o arquivo HDF5 para salvar as recomendações."""
        create_hdf5_file(self.hdf5_filename)

    def __str__(self) -> str:
        return (
            f"n_itens:{self.itens.get_num_itens()}, fold:{self.fold_atual}, "
            f"exper:{self.fase}, reajuste:{self.tempo_reajuste}"
        )

    def metadados_experimento(self):
        """Este método retorna os dados do experimento.

        Returns:
            str: string com os dados do experimento separados por ';'
            para ser utilizado no salvamento das métricas.
        """
        return ";".join(
            map(
                str,
                [
                    self.data_hora_inicio,
                    self.nome_experimento,
                    self.grupo,
                    self.fase,
                    self.fold_atual,
                    self.tempo_reajuste,
                ],
            )
        )

    def get_n_acessos_fase_atual(self):
        """Este método retorna o número de acessos da fase atual.

        Returns:
            int: número de acessos da fase atual.
        """
        return self.num_acessos[self.fase]

    def set_n_acessos_fase_atual(self, n_acessos: int):
        """Este método atualiza o número de acessos da fase atual.

        Args:
            n_acessos (int): número de acessos da fase atual.
        """
        self.num_acessos[self.fase] = n_acessos

    def atualizar_categoria_sessao_u(
        self, acesso: Acesso, ctxto_u: ContextoUsuario
    ) -> None:
        """Este método atualiza a histórico de sessões do usuário no nível de categorias.

        Args:
            acesso (Acesso): acesso do usuário.
            ctxto_u (ContextoUsuario): contexto do usuário.
        """
        id_usuario = acesso.id_usuario
        categoria = acesso.categoria_item
        self.hist_categ_usuario.setdefault(id_usuario, []).append(categoria)
        if ctxto_u.prox_ts is None:
            del self.hist_categ_usuario[id_usuario]

    def get_qtd_categorias(self) -> int:
        """Este método retorna o número máximo de categorias pelo nivel de categorias.

        Returns:
            int: número máximo de categorias.
        """
        return [N_CATEG_AJUSTADAS, N_CATEG_SEMI_AJUS, N_CATEG_ORIGINAIS][
            self.nivel_categorias
        ]

    # type: ignore
    def persistir_recomendacoes(self, sis_recs: list) -> None:
        """Este método salva as recomendações em um arquivo HDF5.

        Args:
            sis_recs (List[SistemaRecomendacao]): a lista de sistemas de recomendação.
            A tipagem foi atrasada pois a classe SistemaRecomendacao não pode ser importada,
            devido ao problema de refrência circular.
        """
        log_entries = []
        for sr in sis_recs:
            batch_recs = sr.get_batch_recs()
            append_to_hdf5(
                self.hdf5_filename,
                self.nome_experimento,
                self.fold_atual,
                sr.alias,
                batch_recs,
                sr.get_num_recs_avaliar(),
            )
            log_entries.append(
                f"ts: {data_tempo_agora()};grupo: {self.grupo};"
                f"exp: {self.nome_experimento};fold: {self.fold_atual};"
                f"sr: {sr.alias};n_recs: {len(batch_recs)}"
            )
            batch_recs.clear()

        with open("./logs/HDF5.log", "a", encoding="UTF-8") as f:
            f.write("\n".join(log_entries) + "\n")

    def cont_itens_janela_tempo(self, ts_min: int, ts_max: int) -> int:
        """Este método retorna a quantidade de itens criados dentro de um intervalo de tempo.

        Args:
            ts_min (int): timestamp mínimo.
            ts_max (int): timestamp máximo.

        Returns:
            int: quantidade de itens criados dentro do intervalo de tempo.
        """
        return sum(1 for _ in self.itens.get_itens_janela_tempo(ts_min, ts_max))
