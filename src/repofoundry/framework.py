"""为 Work 命令匹配框架入口、组合插件并解析服务。"""
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Dict, Protocol, Tuple

from repofoundry.models import ProjectManifest, ProjectProfile
from repofoundry.plugin_catalog import PluginEntry, discover_project_plugins, read_plugin_entry
from repofoundry.plugins import CapabilityRegistry, PluginError
from repofoundry.work import WORK_CAPABILITIES, WorkService, read_project_manifest
from repofoundry.work_extensions import WorkContribution, WorkExtensions


FRAMEWORK_PLUGINS = Path(__file__).parent / "framework_plugins"
WORK_MATCH_REASON = "The project manifest declares work and checkpoint."
PROFILE_PLUGINS = {
    "profile-learning": (ProjectProfile.learning,),
    "learning-participation": (ProjectProfile.learning,),
    "verification-evidence": (ProjectProfile.learning,),
    "learning-synthesis": (ProjectProfile.learning,),
    "minimal-reproduction": (ProjectProfile.learning,),
    "baseline-comparison": (ProjectProfile.learning,),
    "learning-checkpoint": (ProjectProfile.learning,),
    "profile-delivery": (ProjectProfile.delivery,),
    "delivery-spec-criteria": (ProjectProfile.delivery,),
    "delivery-test-integrity": (ProjectProfile.delivery,),
    "delivery-blast-radius": (ProjectProfile.delivery,),
    "delivery-review-brief": (ProjectProfile.delivery,),
    "profile-experimental": (ProjectProfile.experimental,),
}


class WorkServiceFactory(Protocol):
    def __call__(self, root: Path, extensions: WorkExtensions, /, *, manifest: ProjectManifest) -> WorkService: ...


@dataclass(frozen=True)
class WorkProviderBinding:
    """框架随版本发布的入口标识及受信任工厂。"""

    name: str
    factory: WorkServiceFactory


WORK_PROVIDER = WorkProviderBinding("work-checkpoint", WorkService)


def checkpoint_notes(rules, _work, payload):
    return [rule.text for rule in rules if rule.verification_status == payload.get("verification_status")]


def validate_delivery_close(work, event):
    if not work.evidence:
        raise ValueError("Delivery gate: At least one verification evidence item is required before closing work")
    has_test_delete_alert = any("ALERT test files deleted" in ev for ev in work.evidence)
    close_reason = event.payload.get("reason", "")
    if has_test_delete_alert and "test" not in close_reason.lower():
        raise ValueError("Delivery gate: Test file(s) were deleted; close reason must explicitly explain test removal")


@dataclass(frozen=True)
class WorkResolution:
    manifest: ProjectManifest
    provider: PluginEntry
    plugins: Tuple[PluginEntry, ...]
    factory: WorkServiceFactory
    profile_matches: Dict[str, Tuple[ProjectProfile, ...]]

    def create_service(self, root: Path) -> WorkService:
        contributions = [
            WorkContribution(plugin.name, annotate_checkpoint=partial(checkpoint_notes, plugin.checkpoint_annotations))
            for plugin in self.plugins if plugin.checkpoint_annotations
        ]
        if ProjectProfile.delivery in self.manifest.profiles:
            contributions.append(WorkContribution("delivery-gate", validate_close=validate_delivery_close))
        return self.factory(root, WorkExtensions(contributions), manifest=self.manifest)


def resolve_work(root: Path) -> WorkResolution:
    """只解析本地声明，完整组合成功后才交出工作服务工厂。"""
    manifest = read_project_manifest(root)
    if not WORK_CAPABILITIES.issubset(manifest.capabilities):
        raise PluginError("Manifest must declare work and checkpoint capabilities")

    binding = WORK_PROVIDER
    framework_plugin = read_framework_plugin(binding.name)
    if set(framework_plugin.provides) != WORK_CAPABILITIES:
        raise PluginError(f"Framework plugin {binding.name} must provide work and checkpoint: {framework_plugin.entry}")

    profile_matches = {}
    plugins = [framework_plugin]
    selected = set(manifest.profiles)
    for name, profiles in PROFILE_PLUGINS.items():
        matched = tuple(profile for profile in profiles if profile in selected)
        if matched:
            plugins.append(read_framework_plugin(name))
            profile_matches[name] = matched
    plugins.extend(discover_project_plugins(root, manifest))
    registry = CapabilityRegistry(plugins)
    return WorkResolution(
        manifest=manifest,
        provider=registry.provider("work"),
        plugins=registry.plugins,
        factory=binding.factory,
        profile_matches=profile_matches,
    )


def read_framework_plugin(name: str) -> PluginEntry:
    entry = FRAMEWORK_PLUGINS / name / "PLUGIN.md"
    plugin = read_plugin_entry(entry, "framework")
    if plugin.name != name:
        raise PluginError(f"Unbound framework plugin {plugin.name!r} at {entry}")
    return plugin
