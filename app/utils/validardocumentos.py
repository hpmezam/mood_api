# ==============================
# VALIDACIÓN CÉDULA ECUADOR
# ==============================

def validate_cedula_id(v: str):

    if v is None:
        return v

    if not isinstance(v, str):
        raise TypeError("El número de cédula debe ser una cadena")

    v = v.strip()

    if not v.isdigit():
        raise ValueError("La cédula debe contener solo números")

    if len(v) != 10:
        raise ValueError("La cédula debe tener exactamente 10 dígitos")

    provincia = int(v[:2])
    if provincia < 1 or provincia > 24:
        raise ValueError("Código de provincia inválido en la cédula")

    tercer_digito = int(v[2])
    if tercer_digito > 5:
        raise ValueError("Tercer dígito inválido para persona natural")

    coeficientes = [2,1,2,1,2,1,2,1,2]
    suma = 0

    for i in range(9):
        valor = int(v[i]) * coeficientes[i]
        if valor >= 10:
            valor -= 9
        suma += valor

    digito_verificador = (10 - (suma % 10)) % 10

    if digito_verificador != int(v[9]):
        raise ValueError("La cédula no es válida")

    return v


# ==============================
# VALIDACIÓN RUC ECUADOR
# ==============================

def validate_ruc_id(v: str):

    if v is None:
        return v

    if not isinstance(v, str):
        raise TypeError("El número de RUC debe ser una cadena")

    v = v.strip()

    if not v.isdigit():
        raise ValueError("El RUC debe contener solo números")

    if len(v) != 13:
        raise ValueError("El RUC debe tener exactamente 13 dígitos")

    if v[10:] == "000":
        raise ValueError("El RUC no puede terminar en 000")

    provincia = int(v[:2])
    if provincia < 1 or provincia > 24:
        raise ValueError("Código de provincia inválido en el RUC")

    tercer_digito = int(v[2])

    # -------------------------
    # PERSONA NATURAL (0-5)
    # -------------------------
    if tercer_digito < 6:
        validate_cedula_id(v[:10])
        return v

    # -------------------------
    # SOCIEDAD PÚBLICA (6)
    # -------------------------
    elif tercer_digito == 6:
        coeficientes = [3,2,7,6,5,4,3,2]
        suma = sum(int(v[i]) * coeficientes[i] for i in range(8))
        residuo = suma % 11
        digito = 11 - residuo

        if digito == 11:
            digito = 0
        if digito == 10:
            raise ValueError("RUC público inválido")

        if digito != int(v[8]):
            raise ValueError("RUC público inválido")

        return v

    # -------------------------
    # SOCIEDAD PRIVADA (9)
    # -------------------------
    elif tercer_digito == 9:
        coeficientes = [4,3,2,7,6,5,4,3,2]
        suma = sum(int(v[i]) * coeficientes[i] for i in range(9))
        residuo = suma % 11
        digito = 11 - residuo

        if digito == 11:
            digito = 0
        if digito == 10:
            raise ValueError("RUC privado inválido")

        if digito != int(v[9]):
            raise ValueError("RUC privado inválido")

        return v

    else:
        raise ValueError("Tercer dígito inválido para RUC")