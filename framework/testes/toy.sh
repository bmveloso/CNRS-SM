#!/bin/bash

radical="time python3 experimento_recomendacao_completo.py params/toy.json params/0_semFiltro.json params"
# Lista de comandos combinados
comandos=(
    #SRN Simp
    "$radical/2Pop/2_pop_Simples.json | tee logs/pop_s.log"
    "$radical/3Rec/3_rec_Simples.json | tee logs/rec_s.log"
    "$radical/4Coo/4_coo_Simples.json | tee logs/coo_s.log"
    "$radical/5FCI/5_FCI_Simples.json | tee logs/adp_s.log"

    #SRN Adapt
    "$radical/2Pop/2_pop_Adaptavel.json | tee logs/pop_a.log"
    "$radical/3Rec/3_rec_Adaptavel.json | tee logs/rec_a.log"
    "$radical/4Coo/4_coo_Adaptavel.json | tee logs/coo_a.log"
    "$radical/5FCI/5_FCI_Adaptavel.json | tee logs/adp_a.log"
)

# Abrir a primeira aba com o primeiro comando
gnome-terminal --tab -- bash -c "${comandos[0]}; exec bash"

# Loop para abrir abas adicionais com os comandos restantes
for ((i=1; i<${#comandos[@]}; i++)); do
    gnome-terminal --tab -- bash -c "${comandos[i]}; exec bash"
done
