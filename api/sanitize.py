"""Sanitización de inputs de texto."""
import re
import html


def sanitizar_texto(texto, max_len=500):
    """Limpia texto de usuario: elimina tags HTML, caracteres de control, limita longitud."""
    if texto is None:
        return None
    texto = str(texto)
    # Eliminar tags HTML
    texto = re.sub(r'<[^>]+>', '', texto)
    # Eliminar caracteres de control (excepto \n, \t)
    texto = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', texto)
    # Escapar entidades HTML
    texto = html.escape(texto, quote=True)
    # Limitar longitud
    if len(texto) > max_len:
        texto = texto[:max_len]
    return texto.strip()


def sanitizar_dict(datos, campos, max_len=500):
    """Sanitiza campos específicos de un dict."""
    for campo in campos:
        if campo in datos and datos[campo] is not None:
            datos[campo] = sanitizar_texto(datos[campo], max_len)
    return datos
