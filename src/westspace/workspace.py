"""Locate and describe a westspace workspace on disk.

A *workspace* is the directory tree rooted at the one containing ``westspace.yml``
(the same directory that will hold ``.west/`` after ``westspace init``).
"""

import configparser
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from .errors import WorkspaceNotFoundError

CONFIG_NAMES = ("westspace.yml", "westspace.yaml")


@dataclass(frozen=True)
class Workspace:
    """Resolved paths for a single workspace."""

    root: Path
    config_path: Path

    @property
    def west_dir(self) -> Path:
        return self.root / ".west"

    @property
    def venv_dir(self) -> Path:
        return self.root / ".venv"

    @cached_property
    def zephyr_dir(self) -> Path:
        """The zephyr project: ``zephyr.base`` from ``.west/config``, else ``west list``.

        Falls back to ``<root>/zephyr`` before init or when west cannot answer.
        """
        parser = self._west_config()
        base = parser.get("zephyr", "base", fallback="") if parser else ""
        if base:
            return self.root / base
        if self.is_initialized:
            from . import config, west  # west imports this module

            found = west.zephyr_path(config.load(self.config_path), self)
            if found is not None:
                return found
        return self.root / "zephyr"

    @property
    def modules_dir(self) -> Path:
        return self.zephyr_dir.parent / "modules"

    @property
    def is_initialized(self) -> bool:
        return self.west_dir.is_dir()

    def initialized_manifest(self) -> tuple[str, str] | None:
        """``(path, file)`` recorded in ``.west/config`` by ``west init``.

        Returns ``None`` when the file is missing or unreadable.
        """
        parser = self._west_config()
        if parser is None:
            return None
        return (
            parser.get("manifest", "path", fallback=""),
            parser.get("manifest", "file", fallback="west.yml"),
        )

    def _west_config(self) -> configparser.ConfigParser | None:
        """``.west/config`` parsed, or ``None`` when missing or unreadable."""
        config_file = self.west_dir / "config"
        if not config_file.is_file():
            return None
        parser = configparser.ConfigParser()
        try:
            parser.read(config_file)
        except configparser.Error:
            return None
        return parser


def find(start: Path | None = None, *, search_parents: bool = True) -> Workspace:
    """Return the :class:`Workspace` for *start* (default: the current directory).

    With ``search_parents`` (the default) the search walks upward until a config
    file is found; otherwise only *start* itself is checked.
    """
    base = (start or Path.cwd()).resolve()
    candidates = (base, *base.parents) if search_parents else (base,)
    for directory in candidates:
        for name in CONFIG_NAMES:
            config_path = directory / name
            if config_path.is_file():
                return Workspace(root=directory, config_path=config_path)

    where = f"{base} or any parent directory" if search_parents else str(base)
    raise WorkspaceNotFoundError(f"no {CONFIG_NAMES[0]} found in {where}")


def from_args(args) -> Workspace:
    """Resolve the workspace honoring a global ``--workspace/-C`` override."""
    override = getattr(args, "workspace", None)
    if override is not None:
        return find(Path(override), search_parents=False)
    return find()
