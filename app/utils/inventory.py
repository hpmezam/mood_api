from enum import Enum

class InventoryInitialLoadStatus(str, Enum):
    DRAFT = "DRAFT"
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    
class InventoryBucketCode(str, Enum):
    SALE = "SALE"
    PRODUCTION = "PRODUCTION"
    GENERAL = "GENERAL"