from enum import Enum

class BaseUnit(str, Enum):
    UNIT = "UNIT"
    KG = "KG"
    GRAM = "GRAM"
    LITER = "LITER"
    ML = "ML"
    
class ProductType(str, Enum):
    PRODUCIDO = "PRODUCIDO"
    COMPRADO = "COMPRADO"
    
def get_unit_category(unit: BaseUnit) -> str:
    if unit in {BaseUnit.KG, BaseUnit.GRAM}:
        return "WEIGHT"
    if unit in {BaseUnit.LITER, BaseUnit.ML}:
        return "VOLUME"
    return "UNIT"

class BarcodeType(str, Enum):
    EAN13 = "EAN13"
    CODE128 = "CODE128"
    QR = "QR"