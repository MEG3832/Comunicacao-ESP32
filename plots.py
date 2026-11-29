from matplotlib.figure import Figure

def create_figure_mlt3 (
                        signals: list[int],
                        title: str = "Sinais MLT-3",
                        color: str = "#1f77b4"        
                      ) -> Figure:
    fig = Figure (figsize = (8, 3), dpi=100)  # Cria a instância Figure 8X3 com 100 pontos por polegada
    ax = fig.add_subplot(1, 1, 1)   # Cria um espaço na figura (o gráfico propriamente dito)

    ax.set_title (title)
    ax.set_xlabel ("Indice do simbolo / bit")
    ax.set_ylabel ("Nivel")

    ax.set_ylim (-1.5, 1.5) # Limites verticais, com um respiro nas extremidades
    ax.set_yticks ([-1, 0, 1])  # Marcação explícita só em -1, 0, 1
    ax.grid (True, linestyle = "--", alpha = 0.6)   # Ativa a grade de fundo com linha tracejada e transparância de 60%

    # Criar x desse jeito impede que os sinais acabem se sobrepondo (ou quase isso), formando um borrão preto de rótulo de tantos valores
    if signals:
        n_signals = len (signals)
        x_axis = list (range (n_signals + 1))   # Cria uma lista com os pontos de x a serem adicionados
        signals_plot = signals + [signals[-1]]  # Repete o último sinal pra ele ter a mesma largura dos demais (posição y para cada índice)
        ax.step (x = x_axis,
                 y = signals_plot,
                 where = "post",
                 color = color,
                 linewidth = 1)   # Com post, o sinal é válido de x[i] até x[i+1] (degrau)
        ax.set_xlim (0, n_signals)

    fig.tight_layout()  # Ajuda margens internas para que títulos e rótulos não sejam cortados
    return fig