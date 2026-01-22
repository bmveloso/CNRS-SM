from collections import defaultdict
from typing import List
from auxiliares.acesso import Acesso
from auxiliares.contexto_usuario import ContextoUsuario
from auxiliares.constantes import N_REC_JOA
from sistemas_de_recomendacao.sistema_recomendacao import SistemaRecomendacao

class SRFCU_jacc(SistemaRecomendacao):
    """Sistema de Recomendação baseado em Filtragem Colaborativa por Usuário."""
    
    def __init__(
            self,  
            n_recs: int = N_REC_JOA, 
            n_tops: int = N_REC_JOA,
            rec_alvo: bool = False
        ) -> None:

        aleatorio = n_tops > n_recs
        nome = "Filtragem Colaborativa;Memória;Baseado em Usuários;Similaridade de Jaccard"
        alias = (
            f"43-FCUJacc_NR{n_recs}_NT{n_tops}"
            f"{'_A' if aleatorio else ''}{'_RA' if rec_alvo else ''}"
        )

        super().__init__(nome, alias, n_recs, n_tops, aleatorio, rec_alvo, "")
        self.historico_usuarios = defaultdict(set)  # Armazena os itens acessados por cada usuário
        
    def acumular(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> None:
        """Armazena interações usuário-item."""
        usuario = acesso.id_usuario
        item = acesso.id_item
        self.historico_usuarios[usuario].add(item)
        
    def ajustar(self, tempo_corrente: int, ctxt_test) -> None:
        """Ajuste do modelo (opcional, pois a abordagem é baseada em memória)."""
        pass  # Nada a ser feito, pois os dados já estão armazenados em memória

    def recomendar(self, acesso: Acesso, ctxto_u: ContextoUsuario) -> List[int]:
        """Gera recomendações para um usuário baseado em usuários similares.
        Quando o usuário é novo todos usuários são similares a ele, então a recomendação é 'aleatória' em cima de qualquer usuário.
        """
        usuario_alvo = acesso.id_usuario
        item_alvo = acesso.id_item
        itens_alvo = self.historico_usuarios.get(usuario_alvo, set())
        
        similaridades = defaultdict(int)
        for outro_usuario, itens in self.historico_usuarios.items():
            if outro_usuario != usuario_alvo:
                similaridades[outro_usuario] = len(itens_alvo & itens)
        
        usuarios_similares = sorted(similaridades, key=lambda x: similaridades[x], reverse=True)
        
        recomendacoes = set()
        for usuario in usuarios_similares:
            recomendacoes.update(self.historico_usuarios[usuario] - itens_alvo)
            if len(recomendacoes) >= self.n_recs:
                break
        l_recs = list(recomendacoes)
        return self.pos_proces_l_rec(item_alvo, l_recs)
