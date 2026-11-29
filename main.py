from cryptography import (
    bitstream_to_ciphertext,
    ciphertext_to_bitstream,
    decrypt_message,
    encrypt_message,
    generate_keys,
)
from mlt3 import codification_mlt3, decodification_mlt3
from plots import create_figure_mlt3

'''
criptografia -> tranforma em blocos -> codificação de linha com MLT-3 -> descodificação de linha com MLT-3
(vira bloco de novo) -> tranforma em string -> descriptografa
'''

if __name__ == "__main__":

    keys = generate_keys(1000, 5000)
    e, n = keys["public_key"]
    d, _ = keys["private_key"]

    ''' n.bit_length() vê quantos bits são necessários para representar n. Daí 
    vemos se o maior é 16 ou esse valor que obtivemos '''
    block_bits = max(16, n.bit_length())

    print("Public key (e, n): ", (e, n))
    print("Private key (d, n): ", (d, n))
    print("Phi of n: ", keys["phi_n"])
    print("p: ", keys["p"])
    print("q: ", keys["q"])
    print("Block bits: ", block_bits)

    message = "O pé do zé tem xulé!"
    ciphertext = encrypt_message (message, (e, n))
    print ("Ciphertext: ", ciphertext)

    bitstream = ciphertext_to_bitstream (ciphertext, block_bits)

    bin_cod = codification_mlt3 (bitstream)

    fig = create_figure_mlt3(signals=bin_cod)
    fig.savefig("mlt3_signal.png", dpi=150)
    print("Gráfico salvo em mlt3_signal.png")

    bitstream = decodification_mlt3 (bin_cod)

    recovered_ciphertext = bitstream_to_ciphertext (bitstream, block_bits)

    decrypted_message = decrypt_message (recovered_ciphertext, (d, n))
    print ("Decrypted: ", decrypted_message)
