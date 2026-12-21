"""Allowed engineering entity labels and optional extracted attributes."""

from pydantic import BaseModel


class Project(BaseModel):
    """Software project or repository."""

    repository: str | None = None


class ComponentOrService(BaseModel):
    """Deployable service or internal software component."""

    responsibility: str | None = None


class FileArtifact(BaseModel):
    """Source, test or configuration file."""

    path: str | None = None


class Decision(BaseModel):
    """An engineering choice and its justification."""

    rationale: str | None = None


class IncidentOrBug(BaseModel):
    """Defect or incident observed in a system."""

    root_cause: str | None = None


class CommandOrRunbook(BaseModel):
    """Documented operational procedure, never an instruction to execute."""

    purpose: str | None = None


class Dependency(BaseModel):
    """External library, service or tool used by the project."""

    version: str | None = None


ENTITY_TYPES: dict[str, type[BaseModel]] = {
    model.__name__: model
    for model in (
        Project,
        ComponentOrService,
        FileArtifact,
        Decision,
        IncidentOrBug,
        CommandOrRunbook,
        Dependency,
    )
}
