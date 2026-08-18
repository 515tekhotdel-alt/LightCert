"""
Pydantic модели для данных продукции и правил
"""

from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field, validator
from enum import Enum


# ============== ENUMS ==============

class ProductGroup(str, Enum):
    """Группы продукции по ТР ТС 017"""
    TEXTILE = "textile"
    FOOTWEAR = "footwear"
    LEATHER_FUR = "leather_fur"
    CARPETS = "carpets"


class Layer(int, Enum):
    """Слои одежды"""
    FIRST = 1
    SECOND = 2
    THIRD = 3
    NOT_APPLICABLE = 0


class TestEnvironment(str, Enum):
    """Среда испытаний"""
    WATER = "water"
    AIR = "air"
    NOT_APPLICABLE = "not_applicable"


class CertificationType(str, Enum):
    """Форма оценки соответствия"""
    CERTIFICATION = "certification"
    DECLARATION = "declaration"
    DEPENDS = "depends_on_product"


class MaterialType(str, Enum):
    """Типы материалов"""
    NATURAL = "natural"
    POLYESTER = "polyester"
    POLYAMIDE = "polyamide"
    POLYACRYLONITRILE = "polyacrylonitrile"
    PVC = "pvc"
    POLYURETHANE = "polyurethane"
    POLYOLEFIN = "polyolefin"
    SILICONE = "silicone"
    LEATHER_FUR = "leather_fur"
    RUBBER = "rubber"
    VISCOSE_ACETATE = "viscose_acetate"


# ============== МОДЕЛИ ДЛЯ ВХОДНЫХ ДАННЫХ ==============

class ProductCharacteristics(BaseModel):
    """Характеристики продукции для определения показателей"""
    name: str = Field(..., description="Наименование продукции")
    group: Optional[ProductGroup] = Field(None, description="Группа продукции")
    layer: Optional[Layer] = Field(None, description="Слой одежды")
    material: Optional[MaterialType] = Field(None, description="Тип материала")
    product_type: Optional[str] = Field(
        None,
        description="Тип изделия: knit (трикотажное) / woven (швейное) / None (автоопределение)"
    )
    is_sport: bool = Field(False, description="Спортивное назначение")
    is_table_linen: bool = Field(False, description="Столовое/кухонное белье")
    is_denim_dark: bool = Field(False, description="Джинсовая ткань темного тона")
    is_autumn_winter: bool = Field(False, description="Осенне-зимний ассортимент")
    is_summer: bool = Field(False, description="Летнее изделие")
    footwear_subtype: Optional[str] = Field(None, description="Подтип обуви (домашняя, спортивная, зимняя и т.д.)")

    @validator('layer')
    def validate_layer(cls, v, values):
        """Проверка, что слой указан для текстиля"""
        if values.get('group') == ProductGroup.TEXTILE and v is None:
            raise ValueError("Для текстильной продукции необходимо указать слой")
        return v

    @validator('material')
    def validate_material(cls, v, values):
        """Проверка, что материал указан для всех групп"""
        if v is None:
            raise ValueError("Необходимо указать тип материала")
        return v


# ============== МОДЕЛИ ДЛЯ РЕЗУЛЬТАТОВ ==============

class TestNorm(BaseModel):
    """Нормативное значение показателя"""
    value: float
    operator: Literal["not_more", "not_less", "equals", "none"] = "not_more"
    unit: Optional[str] = None
    note: Optional[str] = None


class TestRequirement(BaseModel):
    """Требование к испытанию"""
    id: str = Field(..., description="Идентификатор показателя")
    name: str = Field(..., description="Название показателя")
    unit: Optional[str] = Field(None, description="Единица измерения")
    appendix: Optional[str] = Field(None, description="Приложение ТР ТС")
    description: Optional[str] = Field(None, description="Описание показателя")
    norm: Optional[TestNorm] = Field(None, description="Нормативное значение")
    environment: Optional[TestEnvironment] = Field(None, description="Среда испытаний")
    is_required: bool = True
    category: Literal["biological", "chemical", "mechanical", "other"] = "other"
    methods: List[str] = Field(default_factory=list, description="Методы испытаний для данного показателя")


class TestResult(BaseModel):
    """Результат подбора показателей для продукции"""
    product_name: str
    group: ProductGroup
    layer: Optional[Layer]
    material: MaterialType
    certification_type: CertificationType
    test_environment: Optional[TestEnvironment]
    requirements: List[TestRequirement] = Field(default_factory=list)
    exceptions_applied: List[str] = Field(default_factory=list)
    notes: List[str] = Field(default_factory=list)

    model_config = {"arbitrary_types_allowed": True}


# ============== МОДЕЛИ ДЛЯ ЗАГРУЗКИ ИЗ JSON ==============

class RuleCondition(BaseModel):
    """Условие применения правила"""
    group: Optional[ProductGroup] = None
    layer: Optional[Layer] = None
    material: Optional[List[MaterialType]] = None
    type: Optional[str] = None
    design: Optional[str] = None
    fabric_type: Optional[str] = None


class RuleResult(BaseModel):
    """Результат применения правила"""
    tests: List[str] = Field(default_factory=list)
    environment: Optional[TestEnvironment] = None
    certification_type: Optional[CertificationType] = None


class TestRule(BaseModel):
    """Правило подбора показателей"""
    id: str
    condition: RuleCondition
    result: RuleResult
    description: Optional[str] = None


class ExceptionCondition(BaseModel):
    """Условие применения исключения"""
    group: Optional[ProductGroup] = None
    layer: Optional[Layer] = None
    type: Optional[str] = None
    design: Optional[str] = None
    fabric_type: Optional[str] = None


class ExceptionRule(BaseModel):
    """Правило-исключение"""
    id: str
    condition: ExceptionCondition
    excluded_tests: List[str] = Field(default_factory=list)
    adjustments: Optional[Dict[str, int]] = None
    reason: str
    note: Optional[str] = None