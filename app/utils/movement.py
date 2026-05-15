from enum import Enum

class MovementType(str, Enum):
    
    """Describe qué pasa con el stock"""
    
    PURCHASE = "PURCHASE"
    SALE = "SALE"
    PRODUCTION_IN = "PRODUCTION_IN"
    PRODUCTION_OUT = "PRODUCTION_OUT"
    WASTE = "WASTE"
    GIFT = "GIFT"
    INTERNAL_CONSUMPTION = "INTERNAL_CONSUMPTION"
    ADJUSTMENT = "ADJUSTMENT"
    INITIAL_STOCK = "INITIAL_STOCK"
    
class ReferenceType(str, Enum):
    
    """Describe de dónde vino el movimiento"""
      
    PURCHASE = "PURCHASE"
    SALE = "SALE"
    PRODUCTION = "PRODUCTION"
    INITIAL_LOAD = "INITIAL_LOAD"
    MANUAL = "MANUAL"