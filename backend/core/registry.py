from typing import TypeVar, Type, Callable

T = TypeVar("T")


class Registry:
    """
    Generic plugin registry.
    Anything (attack, adapter, evaluator, loader, defense) registers
    itself by a string key. The pipeline only ever calls registry.get("key").
    """

    def __init__(self, name: str) -> None:
        self._name = name
        self._registry: dict[str, type] = {}

    def register(self, key: str) -> Callable[[Type[T]], Type[T]]:
        def decorator(cls: Type[T]) -> Type[T]:
            if key in self._registry:
                raise KeyError(f"[{self._name}] Key '{key}' is already registered.")
            self._registry[key] = cls
            return cls
        return decorator

    def get(self, key: str) -> type:
        if key not in self._registry:
            raise KeyError(
                f"[{self._name}] Key '{key}' not found. "
                f"Available: {list(self._registry.keys())}"
            )
        return self._registry[key]

    def available(self) -> list[str]:
        return list(self._registry.keys())


# Global registries — one per plugin type
attack_registry    = Registry("AttackRegistry")
adapter_registry   = Registry("AdapterRegistry")
loader_registry    = Registry("LoaderRegistry")
evaluator_registry = Registry("EvaluatorRegistry")
defense_registry   = Registry("DefenseRegistry")   # ← new
