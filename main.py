from __future__ import annotations

import argparse
import os
import sys
from typing import Optional

from PIL import Image


def bytes_to_bits(data: bytes) -> str:
    bits = []
    for byte in data:
        bits.append(format(byte, "08b"))
    return "".join(bits)


def bits_to_bytes(bits: str) -> bytes:
    if len(bits) % 8 != 0:
        raise ValueError("La longitud de bits no es múltiplo de 8")
    out = bytearray()
    for i in range(0, len(bits), 8):
        out.append(int(bits[i : i + 8], 2))
    return bytes(out)


def int_to_32bits(value: int) -> str:
    if value < 0 or value > 0xFFFFFFFF:
        raise ValueError("El valor para longitud debe caber en 32 bits")
    return format(value, "032b")


def bits_capacity_for_image(img: Image.Image) -> int:
    width, height = img.size
    # 3 canales (R, G, B), 1 bit por canal
    return width * height * 3


def hide_message(image_path: str, message: str, output_path: str) -> bool:
    try:
        img = Image.open(image_path)
    except FileNotFoundError:
        print("Error: La imagen de entrada no existe.")
        return False
    except Exception as exc:
        print(f"Error al abrir la imagen: {exc}")
        return False

    if img.mode != "RGB":
        img = img.convert("RGB")

    pixels = img.load()
    width, height = img.size

    # Codificar el mensaje como UTF-8 para soportar acentos y emojis
    message_bytes = message.encode("utf-8")
    message_len_bytes = len(message_bytes)

    # Prefijar 32 bits con la longitud (en BYTES) para extracción sin conocer la longitud
    header_bits = int_to_32bits(message_len_bytes)
    data_bits = header_bits + bytes_to_bits(message_bytes)

    capacity_bits = bits_capacity_for_image(img)
    if len(data_bits) > capacity_bits:
        print(
            "Error: El mensaje es demasiado largo para esta imagen. "
            f"Capacidad: {capacity_bits} bits, Requeridos: {len(data_bits)} bits"
        )
        return False

    bit_index = 0
    total_bits = len(data_bits)
    for y in range(height):
        for x in range(width):
            if bit_index >= total_bits:
                break
            r, g, b = pixels[x, y]

            if bit_index < total_bits:
                r = (r & ~1) | int(data_bits[bit_index])
                bit_index += 1
            if bit_index < total_bits:
                g = (g & ~1) | int(data_bits[bit_index])
                bit_index += 1
            if bit_index < total_bits:
                b = (b & ~1) | int(data_bits[bit_index])
                bit_index += 1

            pixels[x, y] = (r, g, b)
        if bit_index >= total_bits:
            break

    try:
        # Guardar en BMP para evitar compresión con pérdida
        img.save(output_path, "BMP")
    except Exception as exc:
        print(f"Error al guardar la imagen de salida: {exc}")
        return False

    print(f"Mensaje ocultado y guardado en {output_path}")
    return True


def extract_message(
    image_path: str,
    length_chars_legacy: Optional[int] = None,
) -> str:
    try:
        img = Image.open(image_path)
    except FileNotFoundError:
        raise FileNotFoundError("La imagen de entrada no existe.")
    except Exception as exc:
        raise RuntimeError(f"Error al abrir la imagen: {exc}")

    if img.mode != "RGB":
        img = img.convert("RGB")

    pixels = img.load()
    width, height = img.size

    capacity_bits = bits_capacity_for_image(img)

    # Si se provee longitud (modo legado), extraer exactamente longitud*8 bits
    if length_chars_legacy is not None:
        if length_chars_legacy < 0:
            raise ValueError("La longitud (caracteres) no puede ser negativa")
        total_bits = length_chars_legacy * 8
        if total_bits > capacity_bits:
            raise ValueError(
                "La longitud solicitada excede la capacidad de la imagen"
            )
        bits_collected = []
        bit_index = 0
        for y in range(height):
            for x in range(width):
                if bit_index >= total_bits:
                    break
                r, g, b = pixels[x, y]
                bits_collected.append(str(r & 1))
                bit_index += 1
                if bit_index < total_bits:
                    bits_collected.append(str(g & 1))
                    bit_index += 1
                if bit_index < total_bits:
                    bits_collected.append(str(b & 1))
                    bit_index += 1
            if bit_index >= total_bits:
                break
        payload_bits = "".join(bits_collected)
        # Modo legado: asumimos texto básico (podría fallar con UTF-8 multibyte)
        try:
            return bits_to_bytes(payload_bits).decode("utf-8")
        except UnicodeDecodeError:
            # Último recurso: decodificar como latin-1 para no romper
            return bits_to_bytes(payload_bits).decode("latin-1")

    # Modo con prefijo de longitud (recomendado)
    # 1) Leer primeros 32 bits para conocer la longitud en bytes
    header_bits = []
    bit_index = 0
    for y in range(height):
        for x in range(width):
            r, g, b = pixels[x, y]
            if bit_index < 32:
                header_bits.append(str(r & 1))
                bit_index += 1
            if bit_index < 32:
                header_bits.append(str(g & 1))
                bit_index += 1
            if bit_index < 32:
                header_bits.append(str(b & 1))
                bit_index += 1
            if bit_index >= 32:
                break
        if bit_index >= 32:
            break

    if len(header_bits) < 32:
        raise RuntimeError("No se pudo leer el encabezado de longitud (32 bits)")

    message_len_bytes = int("".join(header_bits), 2)
    payload_bits_needed = message_len_bytes * 8
    total_bits_needed = 32 + payload_bits_needed
    if total_bits_needed > capacity_bits:
        raise ValueError(
            "Los bits requeridos según longitud exceden la capacidad de la imagen"
        )

    # 2) Continuar leyendo el resto de bits del mensaje
    bits_collected = []
    collected = 0
    # Continuamos desde el siguiente píxel/comp después de los 32 bits
    # Recorremos toda la imagen nuevamente por claridad
    bit_index = 0
    for y in range(height):
        for x in range(width):
            r, g, b = pixels[x, y]
            for channel_bit in (r & 1, g & 1, b & 1):
                if bit_index >= 32:  # saltar los primeros 32 bits del encabezado
                    if collected < payload_bits_needed:
                        bits_collected.append(str(channel_bit))
                        collected += 1
                    else:
                        break
                bit_index += 1
            if collected >= payload_bits_needed:
                break
        if collected >= payload_bits_needed:
            break

    payload = bits_to_bytes("".join(bits_collected))
    return payload.decode("utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Esteganografía LSB para imágenes BMP con prefijo de longitud de 32 bits"
        )
    )

    sub = parser.add_subparsers(dest="command", required=True)

    p_hide = sub.add_parser("hide", help="Ocultar un mensaje en una imagen")
    p_hide.add_argument("--image", required=True, help="Ruta de la imagen BMP origen")
    p_hide.add_argument("--out", required=True, help="Ruta de salida BMP")
    source_group = p_hide.add_mutually_exclusive_group(required=True)
    source_group.add_argument(
        "--text", help="Mensaje en texto plano a ocultar (UTF-8)")
    source_group.add_argument(
        "--file", help="Ruta a un archivo de texto a ocultar (UTF-8)")

    p_extract = sub.add_parser("extract", help="Extraer un mensaje de una imagen")
    p_extract.add_argument("--image", required=True, help="Ruta de la imagen BMP")
    p_extract.add_argument(
        "--out",
        help="Ruta de salida del texto extraído (si se omite, se imprime en consola)",
    )
    p_extract.add_argument(
        "--length-chars",
        type=int,
        help=(
            "Modo legado: longitud del mensaje en caracteres. "
            "Si no se indica, se usa el prefijo de 32 bits."
        ),
    )

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "hide":
        if args.text is not None:
            message = args.text
        else:
            try:
                with open(args.file, "r", encoding="utf-8") as f:
                    message = f.read()
            except FileNotFoundError:
                print("Error: No se encontró el archivo de mensaje.")
                return 1
            except Exception as exc:
                print(f"Error al leer el archivo de mensaje: {exc}")
                return 1

        ok = hide_message(args.image, message, args.out)
        return 0 if ok else 2

    if args.command == "extract":
        try:
            text = extract_message(args.image, args.length_chars)
        except Exception as exc:
            print(f"Error al extraer el mensaje: {exc}")
            return 3

        if args.out:
            try:
                with open(args.out, "w", encoding="utf-8") as f:
                    f.write(text)
            except Exception as exc:
                print(f"Error al escribir el archivo de salida: {exc}")
                return 4
            print(f"Mensaje extraído guardado en {args.out}")
        else:
            print(text)
        return 0

    # No debería llegar aquí
    return 1


if __name__ == "__main__":
    sys.exit(main())


