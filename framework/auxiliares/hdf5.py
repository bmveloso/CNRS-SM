"""Este módulo contém funções para criar e manipular arquivos HDF5 para salvar recomendações."""

import os
from typing import Dict, Iterator, List, Tuple, Optional, Union
import json
import h5py
from filelock import FileLock
import pandas as pd


def create_hdf5_file(filename: str) -> None:
    """Este método cria o arquivo HDF5 para salvar as recomendações.

    Args:
            filename (str): nome do arquivo HDF5
    """
    if not os.path.exists(filename):
        with h5py.File(filename, "w"):
            pass  # O arquivo é criado sem datasets iniciais
        print(f"\tArquivo '{filename}' criado.")
    else:
        print(f"\tArquivo '{filename}' já existe.")


def append_to_hdf5(
    filename: str,
    exp_name: str,
    fold: int,
    sr_alias: str,
    batch: Dict[Tuple[int, int, int, int], List[int]],
    n_recs: int,
) -> None:
    """Este método adiciona um batch de recomendações ao arquivo HDF5.
    Implementa um mecanismo de lock para garantir que a escrita seja feita de forma segura.
    Se o experimento for repetido (mesmo nome experimento, fold e alias do SR),
    o método vai subescrever as recomendações nos dados existente.

    Args:
        filename (str): nome do arquivo HDF5
        exp_name (str): nome do experimento.
        fold (int): número do fold.
        sr_alias (str): alias do sistema de recomendação.
        batch (Dict[Tuple[int, int, int, int], List[int]]): dicionario das recomendações por acesso
            tupla(ts, id_usuario, id_item, n_acesso_u).
        n_recs: numero de itens na lista de recomendações.
    """

    def ensure_dataset(group: h5py.Group, fold: int, n_recs: int) -> h5py.Dataset:
        fold_name = f"fold_{fold}"
        if fold_name in group:
            del group[fold_name]
        # Cria dataset com shape (0, 4 + n_recs), para armazenar timestamp, user_id, item_id, n_acessos
        max_shape = (None, 4 + n_recs)
        dataset = group.create_dataset(
            fold_name, (0, 4 + n_recs), maxshape=max_shape, dtype="int32"
        )
        return dataset

    def append_entries(
        dataset: h5py.Dataset,
        batch: Dict[Tuple[int, int, int, int], List[int]],
        n_recs: int,
    ) -> None:
        new_entries = []
        for (ts, user_id, item_id, n_acessos), recs in batch.items():
            while len(recs) < n_recs:
                recs.append(-1)
            new_entries.append([ts, user_id, item_id, n_acessos] + recs)

        num_new_entries = len(new_entries)
        dataset.resize((dataset.shape[0] + num_new_entries, dataset.shape[1]))
        dataset[-len(new_entries) :] = new_entries

    # Código principal da função append_to_hdf5
    lock = FileLock(f"{filename}.lock")
    with lock:
        with h5py.File(filename, "a") as f:
            group = f.require_group(f"{exp_name}/{sr_alias}")
            dataset = ensure_dataset(group, fold, n_recs)
            append_entries(dataset, batch, n_recs)


def load_hdf5(
    filename: str, exp_name: str, fold: int, sr_alias: str
) -> Dict[Tuple[int, int, int, int], List[int]]:
    """Este método carrega as recomendações de um arquivo HDF5, de um experimento, fold e
    SR específicos, e retorna o dicionário dos acessos e recomendações.
    Esta versão utiliza a função load_hdf5_iterator.

    Args:
        filename (str): nome do arquivo HDF5
        exp_name (str): nome do experimento.
        fold (int): numero do fold.
        sr_alias (str): alias do sistema de recomendação.

    Returns:
        Dict[Tuple[int, int, int, int], List[int]]: dicinário das recomendações por acesso.
    """
    iterator = load_hdf5_iterator(filename, exp_name, [fold], sr_alias)
    recommendations = {key: value for _, key, value in iterator}
    return recommendations


def load_hdf5_iterator(
    filename: str, exp_name: str, folds: List[int], sr_alias: str
) -> Iterator[Tuple[Tuple[int, int], Tuple[int, int, int, int], List[int]]]:
    """Este método carrega as recomendações de um arquivo HDF5 e retorna um iterator.

    Args:
        filename (str): nome do arquivo HDF5.
        exp_name (str): nome do experimento.
        folds (List[int]): lista de números dos folds.
        sr_alias (str): alias do sistema de recomendação.

    Yields:
        Tuple[Tuple[int, int], Tuple[int, int, int, int], List[int]]:
        tupla no formato: ((n_fold, n_linha), (ts, id_usuario, id_item, n_acesso_u), [lista_recs]).
    """

    f = h5py.File(filename, "r")  # Abrimos o arquivo manualmente
    try:
        cont_l = 0
        group = f[f"{exp_name}/{sr_alias}"]
        assert isinstance(group, h5py.Group)

        # Itera sobre cada fold na lista fornecida
        for fold in folds:
            dataset_name = f"fold_{fold}"
            if dataset_name in group:
                dataset = group[dataset_name]
                assert isinstance(dataset, h5py.Dataset)

                # Itera sobre as linhas do dataset e gera os valores
                for row in dataset:
                    cont_l += 1
                    key = (row[0], row[1], row[2], row[3])
                    value = [v for v in row[4:] if v != -1]  # Remove valores -1
                    yield (fold, cont_l), key, value
    finally:
        # f.close()  #arquivo não pode ser fechado explicitamente
        return


def get_hdf5_metadata(
    filename: str,
    exp_name: Optional[str] = None,
    folds: Optional[List[int]] = None,
    sr_aliases: Optional[List[str]] = None,
) -> str:
    """Obtém os valores de exp_name, fold e sr_alias do arquivo HDF5, com opções de filtro.

    Args:
        filename (str): nome do arquivo HDF5.
        exp_name (Optional[str], optional): nome do experimento. Se não for fornecido,
            os dados de todos os experimentos serão retornados. Defaults to None.
        folds (Optional[List[int]], optional): lista de números de folds. Se não for fornecido,
            todos os folds serão retornados. Defaults to None.
        sr_aliases (Optional[List[str]], optional): lista de aliases dos SRs. Se não for fornecido,
            todos os SRs serão retornados. Defaults to None.

    Returns:
        List[Tuple[str, List[int], List[str]]]: Lista de tuplas com exp_name, folds e sr_aliases.
    """

    def get_experiments(f: h5py.File, exp_name: Optional[str]) -> List[str]:
        return [exp_name] if exp_name else list(f.keys())

    def get_sr_aliases(
        exp_group: h5py.Group, sr_aliases: Optional[List[str]]
    ) -> List[str]:
        return sr_aliases if sr_aliases else list(exp_group.keys())

    def get_fold_numbers(sr_group: h5py.Group, folds: Optional[List[int]]) -> List[int]:
        return folds if folds else [int(fold.split("_")[1]) for fold in sr_group.keys()]

    metadata = []

    with h5py.File(filename, "r") as f:
        experiments = get_experiments(f, exp_name)

        for experiment in experiments:
            exp_group = f[experiment]
            assert isinstance(exp_group, h5py.Group)
            sr_aliases_in_exp = get_sr_aliases(exp_group, sr_aliases)

            folds_set = set()

            for sr_alias in sr_aliases_in_exp:
                sr_group = exp_group[sr_alias]
                assert isinstance(sr_group, h5py.Group)
                fold_numbers = get_fold_numbers(sr_group, folds)
                folds_set.update(fold_numbers)

            metadata.append(
                {
                    "experiment": experiment,
                    "folds": sorted(folds_set),
                    "sr_aliases": sr_aliases_in_exp,
                }
            )

    return json.dumps(metadata, indent=4)


def hdf5_to_dataframe(
    filename: str,
    exp_name: Optional[str] = None,
    folds: Optional[List[int]] = None,
    sr_aliases: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Este método converte um arquivo HDF5 em um DataFrame, organizando as
    recomendações por colunas rank_k.

    Args:
        filename (str): nome do arquivo HDF5.
        exp_name (Optional[str], optional): nome do experimento.
            Se não for fornecido, as recomendações de todos os experimentos serão retornadas.
            Defaults to None.
        folds (Optional[List[int]], optional): lista de números de folds.
            Se não for fornecido, todas as recomendações de todos os folds serão retornadas.
            Defaults to None.
        sr_aliases (Optional[List[str]], optional): lista de aliases dos SRs.
            Se não for fornecido, todas as recomendações de todos os SRs serão retornadas.
            Defaults to None.

    Returns:
        pd.DataFrame: dataframe com as recomendações por experimento, fold, SR e acesso,
            listadas por rank.
    """

    def get_experiments(f: h5py.File, exp_name: Optional[str]) -> List[str]:
        return [exp_name] if exp_name else list(f.keys())

    def get_sr_aliases(
        exp_group: h5py.Group, sr_aliases: Optional[List[str]]
    ) -> List[str]:
        return sr_aliases if sr_aliases else list(exp_group.keys())

    def get_fold_numbers(sr_group: h5py.Group, folds: Optional[List[int]]) -> List[int]:
        return folds if folds else [int(fold.split("_")[1]) for fold in sr_group.keys()]

    def load_recs(dataset: h5py.Dataset) -> Dict[str, List[Union[int, str]]]:
        data = {"timestamp": [], "user_id": [], "item_id": [], "n_acessos": []}
        # Descobre o número máximo de itens recomendados para nomear as colunas rank_k
        max_recs = max(len(row) - 4 for row in dataset)
        # Inicializa colunas de recomendação (rank_1, rank_2, ..., rank_k)
        for k in range(1, max_recs + 1):
            data[f"rank_{k}"] = []
        # Percorre cada linha do dataset
        for row in dataset:
            timestamp, user_id, item_id, n_acessos = row[:4]
            recommended_items = row[4:]
            # Adiciona valores das colunas fixas
            data["timestamp"].append(timestamp)
            data["user_id"].append(user_id)
            data["item_id"].append(item_id)
            data["n_acessos"].append(n_acessos)
            # Preenche as colunas de recomendação, coloca None para posições sem recomendação
            for k in range(1, max_recs + 1):
                if k <= len(recommended_items):
                    data[f"rank_{k}"].append(recommended_items[k - 1])
                else:
                    data[f"rank_{k}"].append(None)
        return data

    # Código principal da função hdf5_to_dataframe
    dataframes = []
    with h5py.File(filename, "r") as f:
        experiments = get_experiments(f, exp_name)

        for experiment in experiments:
            exp_group = f[experiment]
            assert isinstance(exp_group, h5py.Group)
            sr_aliases_in_exp = get_sr_aliases(exp_group, sr_aliases)

            for sr_alias in sr_aliases_in_exp:
                sr_group = exp_group[sr_alias]
                assert isinstance(sr_group, h5py.Group)
                fold_numbers = get_fold_numbers(sr_group, folds)

                for fold_number in fold_numbers:
                    fold_name = f"fold_{fold_number}"
                    if fold_name in sr_group:
                        dataset = sr_group[fold_name]
                        assert isinstance(dataset, h5py.Dataset)
                        rec_data = load_recs(dataset)

                        # Adiciona informações extras (experimento, fold, sr)
                        n_v = len(rec_data["timestamp"])
                        rec_data["experiment"] = [experiment] * n_v
                        rec_data["fold"] = [fold_number] * n_v
                        rec_data["sr"] = [sr_alias] * n_v

                        # Converte para DataFrame e adiciona à lista
                        df = pd.DataFrame(rec_data)
                        dataframes.append(df)

    # Concatena todos os DataFrames em um único
    full_df = pd.concat(dataframes, ignore_index=True)
    return full_df


def verificar_e_apagar_lock(arquivo):
    """Verifica a existência do arquivo lock do h5 e, se ele existir, apaga-o."""
    if os.path.exists(arquivo):
        os.remove(arquivo)
        print(f"O arquivo '{arquivo}' foi apagado.")
        return True
    else:
        print(f"O arquivo '{arquivo}' não existe.")
        return False


def main():
    """Função principal para testar as funções do módulo."""
    filename = "./recs_por_exp_fold_sr.h5"
    create_hdf5_file(filename)

    # Adicionando lotes de recomendações para diferentes SRs dentro de um experimento e fold
    batch_1: Dict[Tuple[int, int, int, int], List[int]] = {
        (0, 100, 2000, 1): [
            1000,
            1002,
            3000,
            4000,
            1002,
            3000,
            40001,
            1002,
            3000,
            4000,
        ],
        (0, 101, 2000, 1): [
            1001,
            2001,
            3001,
            4001,
            1002,
            3000,
            40001,
            1002,
            3000,
            4000,
        ],
        (1, 101, 1002, 2): [
            4001,
            2002,
            1001,
            4001,
            1002,
            3000,
            40001,
            1002,
            3000,
            4000,
        ],
    }
    batch_2: Dict[Tuple[int, int, int, int], List[int]] = {
        (1, 102, 2001, 1): [
            5000,
            5001,
            5002,
            5003,
            1002,
            3000,
            40001,
            1002,
            3000,
            4000,
        ],
        (2, 103, 2002, 1): [
            6000,
            6001,
            6002,
            6003,
            1002,
            3000,
            40001,
            1002,
            3000,
            4000,
        ],
    }

    # Salvando lotes
    append_to_hdf5(filename, "experiment1", 0, "SR1", batch_1, 10)
    append_to_hdf5(filename, "experiment2", 0, "SR2", batch_2, 10)
    # Gerando duplicatas, que não devem ser adicionadas
    append_to_hdf5(filename, "experiment1", 0, "SR1", batch_1, 10)
    append_to_hdf5(filename, "experiment2", 0, "SR2", batch_2, 10)

    # Carregando dados do arquivo para verificar
    loaded_recs_sr1 = load_hdf5(filename, "experiment1", 0, "SR1")
    loaded_recs_sr2 = load_hdf5(filename, "experiment2", 0, "SR2")
    print("SR1:", loaded_recs_sr1)
    print("SR2:", loaded_recs_sr2)

    # Convertendo todo o arquivo HDF5 para um DataFrame
    df = hdf5_to_dataframe(filename)
    print(df)


if __name__ == "__main__":
    main()
