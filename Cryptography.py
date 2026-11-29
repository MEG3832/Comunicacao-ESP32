# adaptado de https://www.youtube.com/watch?v=D_PfV_IcUdA

import random
import math

''' ==================== Cálculos ==================== '''

def is_prime (number) -> bool:
    if number < 2:
        return False
    for i in range(2, number // 2 + 1):
        if number % i == 0:
            return False
    return True

def generate_prime (min_value, max_value) -> int:
    prime = random.randint(min_value, max_value)
    while not is_prime (prime):
        prime = random.randint(min_value, max_value)
    return prime

def mod_inverse (e, phi) -> int:
    for d in range (3, phi):
        if (d * e) % phi == 1:
            return d
    raise ValueError ("mod_inverse does not exists")

def generate_keys (min_prime: int, max_prime: int) -> dict:

    ''' Começamos escolhendo dois primos grandes (p e q) '''
    p, q = generate_prime(1000, 5000), generate_prime(1000, 5000)

    while p == q:
        q = generate_prime (1000, 5000)

    n = p * q

    ''' Calculamos o totiente (a definição é essa que está aqui embaixo) '''
    phi_n = (p-1) * (q-1)

    '''
    Encontramos a chave de criptografia e, que deve obedecer:
    * 1 < e < phi_n
    * e é coprimo de phi_n (gcd(e, phi_n) = 1)
    '''
    e = random.randint(3, phi_n-1)
    while math.gcd (e, phi_n) != 1:
        e = random.randint (3, phi_n - 1)

    ''' Encontramos a chave de descriptografia d, que deve satisfazer 
    (d * e) % phi = 1, ou seja, d deve ser inverso multiplicativo 
    módulo phi de e. '''
    d = mod_inverse (e, phi_n)

    return {
        "p": p,
        "q": q,
        "n": n,
        "phi_n": phi_n,
        "public_key": (e, n),
        "private_key": (d, n),
    }

''' ==================== Criptografia ==================== '''

def encrypt_message (message: str, public_key: tuple[int, int]) -> list[int] :

    e, n = public_key

    ''' Transforma os caracteres nos seus respectivos valores da tabela ASCI estendida'''
    message_encoded = list(message.encode("latin-1"))

    ''' mensagem criptografada = (message^e) % n '''
    ciphertext = [pow(ch, e, n) for ch in message_encoded]
    return ciphertext

''' Converte cada número cifrado em um bloco binário de largura fixa '''
def ciphertext_to_bitstream (ciphertext: list[int], block_bits: int) -> str:

    return "".join(f"{num:0{block_bits}b}" for num in ciphertext)

''' ==================== Descriptografia ==================== '''

def decrypt_message (cyphertext: list[int], private_key: tuple[int, int]) -> str:

    d, n = private_key

    ''' mensagem descriptografada = (cryptography^d) % n '''
    message_encoded = [pow(ch, d, n) for ch in cyphertext]

    ''' Converte de volta para texto (usando ASCII estendido / latin-1) '''
    decrypted_message = bytes(message_encoded).decode("latin-1")
    return decrypted_message


''' Fatia uma string de bits de tamanho fixo de volta em inteiros do ciphertext '''
def bitstream_to_ciphertext (bitstream: str, block_bits: int) -> list[int]:

    if len (bitstream) % block_bits != 0:
        raise ValueError ("tamanho de bitstream não é múltiplo de block_bits")

    ciphertext = []

    for i in range (0, len(bitstream), block_bits) :
        ''' Guarda a fatia atual de block_bits em bit_block '''
        bit_block = bitstream[i: i + block_bits]

        ''' Converte essa substring binária de base 2 para um inteiro decimal '''
        value = int(bit_block, 2)
        ciphertext.append(value)

    return ciphertext