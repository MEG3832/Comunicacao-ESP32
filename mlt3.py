'''
Codifica um bitstream ('0' e '1') em símbolos MLT-3 (-1, 0, 1) a partir do nível inicial 0:
- Bit '0': mantém o nível atual (last_signal) sem avançar o ciclo de transição.
- Bit '1': avança pelo ciclo de três níveis (0 -> +1 -> 0 -> -1 -> 0 ...)
'''

def codification_mlt3 (bitstream: str) -> list[int]:

    if not bitstream:
        return []

    bin_cod = []
    last_signal = 0
    last_dir = -1

    for bit in bitstream : 
        if bit == '0':
            bin_cod.append(last_signal)
        else:
            signal = last_signal + last_dir*(-1)
            last_signal = signal
            bin_cod.append(signal)

            if signal == 1:
                last_dir = 1
            elif signal == -1:
                last_dir = -1

    return bin_cod

'''
Decodifica uma lista de símbolos MLT-3 de volta para a string de bits ('0' e '1'):
- Se o nível mudou em relação ao anterior, emite '1'.
- Se o nível permaneceu igual, emite '0'.
'''

def decodification_mlt3 (bin_cod: list[int]) -> str:

    if not bin_cod:
        return ""

    bitstream = ""

    if bin_cod[0] == 0:
        bitstream += '0'
    else: 
        bitstream += '1'

    for i in range (1, len(bin_cod)):
        if bin_cod[i] != bin_cod[i-1]:
            bitstream += '1'
        else:
            bitstream += '0'

    return bitstream