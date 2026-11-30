from cryptography import (
    bitstream_to_ciphertext,
    ciphertext_to_bitstream,
    decrypt_message,
    encrypt_message,
    generate_keys,
)
from mlt3 import codification_mlt3, decodification_mlt3
from plots import create_figure_mlt3
from interface import start_interface

'''
criptografia -> tranforma em blocos -> codificação de linha com MLT-3 -> descodificação de linha com MLT-3
(vira bloco de novo) -> tranforma em string -> descriptografa
'''

if __name__ == "__main__":
    # Tirei o teste da criptografia, mas dá pra recuperar ele no histório de pushs
    start_interface()