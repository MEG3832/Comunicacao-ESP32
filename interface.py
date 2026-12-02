import customtkinter as ctk
import master
import slave

def select_mode(root, mode, value) -> None:
    mode.set(value)
    root.destroy()

    if value == "master":
        master.run_master(on_back = start_interface)
    
    elif value == "slave":
        slave.run_slave(on_back = start_interface)
    

def start_interface() -> None:
    ctk.set_appearance_mode("dark")
    root = ctk.CTk()    # Cria a janela principal (root)
    root.title("Comunicação de Dados")
    root.geometry("1200x800")    # Chutei

    mode = ctk.StringVar(value = "")    #Cria uma string para guardar qual modo o usuário quer (master/slave)

    center_frame = ctk.CTkFrame(
        master = root,
        fg_color = "transparent"
    )
    center_frame.place(relx = 0.5, rely = 0.5, anchor = "center")
    # Posiciona o center frame no meio da tela (root)
    # o meio do frame fica em (50% em x, 50% em y) de root

    title = ctk.CTkLabel(   # Texto estático na tela
        master = center_frame,  # Vai aparecer na tela principal (root)
        text = "Selecione o modo de operação",
        font = ("Arial", 28, "bold")
    )
    title.pack(pady = (0, 30))   # Adiciona uma margem de 0 pixels acima e 30 pixels embaixo

    buttons_frame = ctk.CTkFrame(
        master = center_frame,
        fg_color = "transparent"
    )
    buttons_frame.pack()    # pack empilha os elementos do mesmo frame

    btn_master = ctk.CTkButton(
        master = buttons_frame,
        text = "Master",
        width = 220,
        height = 48,
        corner_radius = 999,
        fg_color = "#10B981",
        hover_color = "#059669",    # Cor que aparece quando passamos o mouse em cima
        font=("Arial", 16, "bold"),
        command = lambda: select_mode(root, mode, "master")    # Abre uma nova janela específica pra master
    )
    btn_master.pack(side = "left", padx = 15)

    btn_slave = ctk.CTkButton(
            master = buttons_frame,
            text = "Slave",
            width = 220,
            height = 48,
            corner_radius = 999,
            fg_color = "#10B981",
            hover_color = "#059669",    
            font=("Arial", 16, "bold"),
            command = lambda: select_mode(root, mode, "slave")  # Abre uma nova janela específica pra slave
        )
    btn_slave.pack(side = "right", padx = 15)

    root.mainloop() # Loop que segura a tela
