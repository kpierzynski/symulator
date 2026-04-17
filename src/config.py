from pathlib import Path
from typing import Any, Self

import yaml


class Config:
    _instance: Self | None = None

    def __new__(cls) -> Self:
        if cls._instance is None:
            instance = super().__new__(cls)
            instance._data = cls._load_data()
            cls._instance = instance
        return cls._instance

    @staticmethod
    def _load_data() -> dict[str, Any]:
        config_path = Path(__file__).with_name("config.yaml")
        with open(config_path, "r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle) or {}
        assert isinstance(data, dict)
        return data

    def get(self, key: str) -> Any:
        return self._data.get(key)


config = Config()
