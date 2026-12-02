import time
import serial
import serial.tools.list_ports


def find_esp(expected_role: str, baudrate: int = 115200):
    expected = expected_role.strip().upper()
    ports = serial.tools.list_ports.comports()

    for port_info in ports:
        desc = (port_info.description or "").lower()
        if "bluetooth" in desc:
            continue

        try:
            ser = serial.Serial(port_info.device, baudrate=baudrate, timeout=0.3)
            time.sleep(1.8)
            ser.reset_input_buffer()

            ser.write(b"WHO_ARE_YOU\n")
            deadline = time.time() + 1.5
            while time.time() < deadline:
                line = ser.readline().decode("utf-8", errors="ignore").strip()
                if line == f"ROLE:{expected}":
                    ser.timeout = 0.05
                    return ser

            ser.close()
        except Exception:
            continue

    raise RuntimeError(f"ESP32 ({expected}) não encontrada.")


def send_data(esp, public_key: tuple[int, int]):
    """Envia a chave pública (e, n) do Master para o master.ino difundir."""
    if esp is None or isinstance(esp, dict):
        return
    e, n = public_key
    block_bits = n.bit_length()
    esp.write(f"KEY:{e},{n},{block_bits}\n".encode("utf-8"))


def request_public_key(esp):
    """Pede e lê a chave pública recebida pelo slave.ino."""
    if esp is None or isinstance(esp, dict):
        return None
    esp.write(b"GET_KEY\n")
    time.sleep(0.15)
    while esp.in_waiting > 0:
        line = esp.readline().decode("utf-8", errors="ignore").strip()
        if line.startswith("KEY:"):
            parts = line[4:].split(",")
            if len(parts) == 3:
                e, n, block_bits = int(parts[0]), int(parts[1]), int(parts[2])
                return {"public_key": (e, n), "block_bits": block_bits}
    return None


def send_mlt3(esp, signals: list[int], block_bits: int = 24):
    if esp is None or isinstance(esp, dict):
        return
    signals_str = ",".join(str(s) for s in signals)
    esp.write(f"SEND:{block_bits}|{signals_str}\n".encode("utf-8"))


def receive_mlt3(esp):
    if esp is None or isinstance(esp, dict) or esp.in_waiting == 0:
        return None

    line = esp.readline().decode("utf-8", errors="ignore").strip()
    if line.startswith("DATA|"):
        parts = line.split("|")
        if len(parts) == 4:
            return {
                "mac": parts[1],
                "block_bits": int(parts[2]),
                "signals": [int(x) for x in parts[3].split(",") if x != ""],
            }
    return None