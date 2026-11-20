"""读取框架和项目的 PLUGIN.md，发现过程只处理本地元数据。"""
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

import yaml
from pydantic import BaseModel, ConfigDict, Field, StrictStr, ValidationError, field_validator

from repofoundry.models import Contract, ProjectManifest, VerificationStatus


CHECKPOINT_ANNOTATE = "work.checkpoint.annotate"


class PluginCatalogError(ValueError):
    pass


class CheckpointAnnotation(Contract):
    verification_status: VerificationStatus
    text: StrictStr = Field(min_length=1, pattern=r'\S')


class PluginContributions(Contract):
    checkpoint_annotations: List[CheckpointAnnotation] = Field(
        alias=CHECKPOINT_ANNOTATE, default_factory=list, strict=True,
    )


class PluginMetadata(BaseModel):
    model_config = ConfigDict(extra='allow')
    name: StrictStr = Field(min_length=1, pattern=r'\S')
    description: StrictStr = Field(min_length=1, pattern=r'\S')
    contract_version: StrictStr
    requires: List[StrictStr] = Field(default_factory=list, strict=True)
    provides: List[StrictStr] = Field(default_factory=list, strict=True)
    contributes: PluginContributions = Field(default_factory=PluginContributions)

    @field_validator("requires", "provides")
    @classmethod
    def validate_capabilities(cls, values):
        if any(not value.strip() for value in values):
            raise ValueError("Capability names must be non-blank")
        if len(set(values)) != len(values):
            raise ValueError("Capability names must be unique")
        return values


@dataclass(frozen=True)
class PluginEntry:
    name: str
    description: str
    contract_version: str
    source: str
    entry: Path
    requires: Tuple[str, ...]
    provides: Tuple[str, ...]
    checkpoint_annotations: Tuple[CheckpointAnnotation, ...]

    def summary(self):
        result = {
            "name": self.name,
            "description": self.description,
            "contract_version": self.contract_version,
            "source": self.source,
            "entry": str(self.entry),
            "requires": self.requires,
            "provides": self.provides,
        }
        if self.checkpoint_annotations:
            result["contributes"] = {
                CHECKPOINT_ANNOTATE: [rule.model_dump(mode="json") for rule in self.checkpoint_annotations],
            }
        return result


class UniqueKeysLoader(yaml.SafeLoader):
    pass


def _mapping(loader, node, deep=False):
    loader.flatten_mapping(node)
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, str):
            raise PluginCatalogError('Metadata keys must be strings')
        if key in mapping:
            raise PluginCatalogError(f'Duplicate metadata key: {key}')
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


UniqueKeysLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def read_plugin_entry(path: Path, source: str) -> PluginEntry:
    return _read_entry_and_text(path, source)[0]


def _read_entry_and_text(path: Path, source: str) -> Tuple[PluginEntry, str]:
    try:
        text = path.read_bytes().decode('utf-8')
        lines = text.splitlines()
        if not lines or lines[0].rstrip() != '---':
            raise PluginCatalogError('Missing opening front matter delimiter')
        end = next((i for i in range(1, len(lines)) if lines[i].rstrip() == '---'), None)
        if end is None:
            raise PluginCatalogError('Missing closing front matter delimiter')
        if not '\n'.join(lines[end + 1:]).strip():
            raise PluginCatalogError('Plugin instructions are empty')
        metadata = yaml.load('\n'.join(lines[1:end]), Loader=UniqueKeysLoader)
        parsed = PluginMetadata.model_validate(metadata)
        if parsed.contract_version != '1':
            raise PluginCatalogError(f'Unsupported contract version {parsed.contract_version!r}; supported: "1"')
        requires = tuple(parsed.requires)
        annotations = tuple(parsed.contributes.checkpoint_annotations)
        if annotations and "checkpoint" not in requires:
            requires += ("checkpoint",)
        entry = PluginEntry(parsed.name, parsed.description, parsed.contract_version,
                            source, path.resolve(), requires, tuple(parsed.provides), annotations)
        return entry, text
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError, PluginCatalogError) as exc:
        raise PluginCatalogError(f'{path}: {exc}') from exc


def discover_project_plugins(root: Path, manifest: ProjectManifest) -> List[PluginEntry]:
    """只返回完整的项目插件目录快照；不加载框架插件或组合能力。"""
    root = root.resolve()
    explicit = 'project_plugins_dir' in manifest.model_fields_set
    target = root / manifest.project_plugins_dir
    if not explicit and not target.exists() and not target.is_symlink():
        return []
    try:
        if not target.is_dir():
            raise PluginCatalogError(f'Plugin directory is not accessible: {target}')
        children = sorted(target.iterdir(), key=lambda p: p.name)
        result = []
        names = {}
        for child in children:
            if child.is_symlink() and not child.exists():
                raise PluginCatalogError(f'Broken plugin directory link: {child}')
            if not child.is_dir():
                continue
            entry = child / 'PLUGIN.md'
            plugin = read_plugin_entry(entry, 'project')
            if plugin.name in names:
                raise PluginCatalogError(f'Duplicate plugin name {plugin.name!r}: {names[plugin.name]} and {entry}')
            names[plugin.name] = entry
            result.append(plugin)
        return result
    except OSError as exc:
        raise PluginCatalogError(f'Cannot discover plugins in {target}: {exc}') from exc


def prepare_project_plugin(root: Path, manifest: ProjectManifest, name: str, output: Path) -> None:
    """仅生成可审查的入口候选文件，项目其他资源需单独审查。"""
    project_plugins = {entry.name: entry for entry in discover_project_plugins(root, manifest)}
    if name not in project_plugins:
        raise PluginCatalogError(f"No project plugin named {name!r}")
    entry, text = _read_entry_and_text(project_plugins[name].entry, "project")
    if entry.name != name:
        raise PluginCatalogError(f"Plugin identity changed while preparing {name!r}: {entry.entry}")
    with output.open("xb") as stream:
        stream.write(text.encode("utf-8"))
