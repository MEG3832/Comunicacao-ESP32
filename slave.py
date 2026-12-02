from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import customtkinter as ctk
import cryptography as cryp
import mlt3
import plots
from espfunct import find_esp, request_public_key, send_mlt3

# Falta importar as funções de esp_funct

class SlaveApp:
    def __init__(self, root, on_back_callback = None) -> None:
        self.set_parameters(root, on_back_callback)

        self.create_interface()

    def set_parameters(self, root, on_back_callback):
        self.root = root
        self.on_back_callback = on_back_callback

        self.root.title("Slave - Transmissor")
        self.root.geometry("1200x800")

        #inicializa variáveis que serão preenchidas pela chave vinda do Master
        self.keys = None
        self.block_bits = 24
        self.canvas = None

        try:
            self.esp = find_esp("SLAVE")
            key_data = request_public_key(self.esp)
            if key_data:
                self.keys = key_data
                self.block_bits = key_data["block_bits"]
        except Exception:   # ?
            self.esp = None

    def create_interface(self) -> None:
        if self.esp is not None:
            status_text = "ESP conectada"
            status_color = "#10B981"
        else: 
            status_text = "ESP nao conectada"
            status_color = "#FF6B6B"
        
        # Topo: botão Voltar e status
        top_frame = ctk.CTkFrame(master = self.root, 
                                    fg_color = "transparent")
        top_frame.pack(fill = "x", padx = 25, pady = 12)    # fill = x faz o widget se expandir por todo o eixo x

        ctk.CTkButton(
            master = top_frame,
            text = "Voltar",
            width = 130,
            height = 38,
            corner_radius = 999,
            fg_color = "#10B981",
            hover_color = "#059669",
            font = ("Arial", 14, "bold"),
            command = self.go_back
        ).pack(side = "left")

        self.label_status = ctk.CTkLabel(
            master = top_frame,
            text = status_text,
            font = ("Arial", 14, "bold"),
            text_color = status_color
        )
        self.label_status.pack(side = "right")

        # Mensagem
        message_frame = ctk.CTkFrame(
            master = self.root,
            fg_color = "transparent"
        )
        message_frame.pack(fill="x", padx=25, pady=6)

        ctk.CTkLabel(
            master = message_frame,
            text = "Mensagem",
            font = ("Arial", 14, "bold")
        ).pack(side="left", padx=(0, 10))

        self.entry_message = ctk.CTkEntry(
            master = message_frame,
            placeholder_text = "Digite a sua mensagem...",
            width = 500
        )
        self.entry_message.pack(side = "left")

        ctk.CTkButton(
            master = message_frame,
            text = "Enviar",
            width = 100,
            height = 38,
            corner_radius = 999,
            fg_color = "#10B981",
            hover_color = "#059669",
            font = ("Arial", 14, "bold"),
            command = self.process_message_mlt3
        ).pack(side = "left", padx = 10)

        # Outras labels
        self.label_mlt3 = ctk.CTkLabel(
            master=self.root,
            text="Sinais MLT-3: ",
            font=("Arial", 14, "bold"))
        self.label_mlt3.pack(anchor="w", padx=25, pady=3)

        self.label_binary = ctk.CTkLabel(
            master=self.root,
            text="Bitstream:",
            font=("Arial", 14, "bold"))
        self.label_binary.pack(anchor="w", padx=25, pady=3)

        self.label_cipher = ctk.CTkLabel(
                    master = self.root,
                    text = "Ciphertext: ",
                    font = ("Arial", 14, "bold")
                )
        self.label_cipher.pack(anchor = "w", padx = 25, pady = 3)

        # Área do gráfico

        self.graph_frame = ctk.CTkFrame(
            master = self.root
        )
        self.graph_frame.pack(fill = "both", expand = True, padx = 25, pady = 10)

    def update_graph(self, signals) -> None:
        fig = plots.create_figure_mlt3(
            signals = signals,
            title = "Sinal MLT-3 enviado",
            color = "#10B981"
        )

        if self.canvas is not None: # Destoi o gráfico anterior, se ele existir
            self.canvas.get_tk_widget().destroy()
        self.canvas = FigureCanvasTkAgg(fig, master = self.graph_frame) # Adapta o gráfico (fig) ao wighet criado (graph_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill = "both", expand = True)  # faz o gráfico ocupar todo o espaço de graph_frame

    def process_message_mlt3(self) -> None:
        message = self.entry_message.get()

        if not message:
            return

        if self.keys is None:
            key_data = request_public_key(self.esp)
            if key_data:
                self.keys = key_data
                self.block_bits = key_data["block_bits"]
            else:
                self.label_status.configure(
                    text="Chave pública do Master não encontrada, precisa ligar o Master primeiro",
                    text_color="#FF6B6B",
                )
                return

        ciphertext = cryp.encrypt_message(message, self.keys["public_key"])
        self.label_cipher.configure(text = f"Ciphertext: {ciphertext}")

        bitstream = cryp.ciphertext_to_bitstream(ciphertext, self.block_bits)
        self.label_binary.configure(text = f"Bitstream: {bitstream}")

        signals = mlt3.codification_mlt3(bitstream)
        self.label_mlt3.configure(text = f"Sinais MLT-3: {signals}")

        #packet = {
            #"signals": signals,
            #"mac": "24:6F:28:AA:BB:CC",
            #"block_bits": self.block_bits,
        #}

        self.update_graph(signals)

        if self.esp:
            send_mlt3(self.esp, signals, self.block_bits) #esp_funct
            self.label_status.configure(
                text="Mensagem enviada!",
                text_color="#10B981",
            )

    def close(self):
            if self.esp is not None and not isinstance(self.esp, dict):
                try:
                    self.esp.close()
                except Exception:
                    pass
            self.root.destroy()

    def go_back(self):
        self.close()
        if callable(self.on_back_callback):
            self.on_back_callback()

    def format_preeview(self, value, max_len = 120) -> str:
        text = str(value)
        if(len(text)) <= max_len:
            return text
        return f"{text[:max_len]}..."   # Adiciona "..." quando value é maior que max_len

def run_slave(on_back = None) -> None:
    ctk.set_appearance_mode("dark")
    root = ctk.CTk()
    app = SlaveApp(
        root,
        on_back_callback = on_back
    )
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()

if __name__ == "__main__":
    run_slave()
