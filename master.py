from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from espfunct import find_esp, send_data, receive_mlt3
import customtkinter as ctk
import cryptography as cryp
import plots
import mlt3

# Falta juntar com o esp_funct e os arquivos.ino

class MasterApp:
    def __init__(self, root, on_back_callback = None) -> None:

        self.set_parameters(root, on_back_callback)

        self.create_interface()

        self.check_serial()

    def set_parameters(self, root, on_back_callback) -> None:

        self.root = root
        self.on_back_callback = on_back_callback

        self.root.title("Master - Receptor")
        self.root.geometry("1200x800")

        self.keys = cryp.generate_keys()    # Estou usando os valores padrões dos limites das chaves
        self.block_bits = self.keys["n"].bit_length()


        try:
            self.esp = find_esp("MASTER") # Troque para None para imitar a inexistencia de uma conexão
            send_data(self.esp, self.keys["public_key"])

        except Exception:
            self.esp= None

        #if esp:
        #   send_data(self.esp, self.keys["public_key"])    # esp_funct

        self.canvas = None  # Variável que vai conter os gráficos
        self.after_id = None    # Vaiável que vai conter um temporizador que verifica as mudanças (?)

    def create_interface(self) -> None:
        if self.esp:
            status_text = "ESP conectada (simulacao)"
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

        ctk.CTkLabel(
            master = self.root,
            text = "Master aguardando mensagens...",
            font = ("Arial", 20, "bold")
        ).pack(pady = (4,10))

        # Recepção e codificação
        self.label_sender = ctk.CTkLabel(
            master = self.root,
            text = "Origem: ",
            font = ("Arial", 14, "bold")
        )
        self.label_sender.pack(anchor = "w", padx = 25, pady = 3)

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

        self.label_message = ctk.CTkLabel(
                    master = self.root,
                    text = "Manesagem final: ",
                    font = ("Arial", 14, "bold")
                )
        self.label_message.pack(anchor = "w", padx = 25, pady = 3)

        # Área do gráfico

        self.graph_frame = ctk.CTkFrame(
            master = self.root
        )
        self.graph_frame.pack(fill = "both", expand = True, padx = 25, pady = 10)

    def cancel_after(self) -> None:
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)   # Cancela funções agendadas (como uma checagem)
            self.after_id = None

    def close(self) -> None:
        self.cancel_after()
        if self.esp:
           self.esp.close()
        self.root.destroy()

    def go_back(self) -> None:
        self.close()

        if callable(self.on_back_callback): # Se a on_back_callback for uma variável chamavel
            self.on_back_callback() # Chama essa função (recria a tela anterior)

    def update_graph(self, signals) -> None:
        fig = plots.create_figure_mlt3(
            signals = signals,
            title = "Sinal MLT-3 recebido",
            color = "#10B981"
        )

        if self.canvas is not None: # Destoi o gráfico anterior, se ele existir
            self.canvas.get_tk_widget().destroy()

        self.canvas = FigureCanvasTkAgg(fig, master = self.graph_frame) # Adapta o gráfico (fig) ao wighet criado (graph_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill = "both", expand = True)  # faz o gráfico ocupar todo o espaço de graph_frame

    def check_serial(self) -> None:
        if self.esp is None:
            self.label_status.configure(text = "ESP não conectada", text_color = "#FF6B6B")
            self.after_id = self.root.after(1000, self.check_serial)    # A situação do ESP eh checada novamente a cada 1000ms
            return

        #key_packet = {
        #     "public_key": self.keys["public_key"],
        #     "block_bits": self.block_bits
        #}
        #send_data(self.esp, key_packet)

        # Leitura real via esp_funct
        packet = receive_mlt3(self.esp)    # Tenta ler um pacote (acho que eh do esp_funct)
        if packet:
            self.process_received_mlt3(
                packet["signals"],
                packet["mac"],
                packet.get("block_bits", self.block_bits)
            )

        

        # Simulação
        #plaintext = "Teste Master"
        #ciphertext = cryp.encrypt_message(plaintext, self.keys["public_key"])
        #bitstream = cryp.ciphertext_to_bitstream(ciphertext, self.block_bits)
        #signals = mlt3.codification_mlt3(bitstream)

        #packet = {
        #    "signals": signals,
        #    "mac": "24:6F:28:AA:BB:CC",
        #    "block_bits": self.block_bits,
        #}

        #if packet:
        #    self.process_received_mlt3(
        #        packet["signals"],
        #        packet["mac"],
        #        packet.get("block_bits", self.block_bits)
        #    )

        self.after_id = self.root.after(500, self.check_serial)

    def process_received_mlt3(self, signals, mac, block_bits) -> None:
        self.update_graph(signals)

        self.label_sender.configure(text = f"Origem: {mac}")
        self.label_mlt3.configure(text = f"Sinais MLT-3: {self.format_preeview(signals)}")

        # MLT-3 -> bitstream
        bitstream = mlt3.decodification_mlt3(signals)
        self.label_binary.configure(text = f"Bitsteam: {self.format_preeview(bitstream)}")

        # bitstream -> ciphertext
        ciphertext = cryp.bitstream_to_ciphertext(bitstream, block_bits)
        self.label_cipher.configure(text = f"Ciphertext: {self.format_preeview(ciphertext)}")

        # ciphertext -> mensagem original
        original_text = cryp.decrypt_message(ciphertext, self.keys["private_key"])
        self.label_message.configure(text = f"Mensagem final: {original_text}")

    def format_preeview(self, value, max_len = 90) -> str:
        text = str(value)
        if(len(text)) <= max_len:
            return text
        return f"{text[:max_len]}..."   # Adiciona "..." quando value é maior que max_len

def run_master(on_back = None) -> None:
    ctk.set_appearance_mode("dark")
    root = ctk.CTk()
    app = MasterApp(
        root,
        on_back_callback = on_back
    )
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()