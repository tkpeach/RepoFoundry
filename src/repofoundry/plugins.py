"""按已验证的插件声明组合能力。"""
from typing import Dict, Iterable, List

from repofoundry.plugin_catalog import PluginEntry


class PluginError(ValueError):
    pass


class CapabilityRegistry:
    """检查跨插件冲突并按依赖顺序排列插件。"""

    def __init__(self, plugins: Iterable[PluginEntry]):
        pending = list(plugins)
        names: Dict[str, PluginEntry] = {}
        providers: Dict[str, PluginEntry] = {}
        for plugin in pending:
            if plugin.name in names:
                first = names[plugin.name]
                raise PluginError(f"Duplicate plugin name {plugin.name!r}: {first.entry} and {plugin.entry}")
            names[plugin.name] = plugin
            for capability in plugin.provides:
                if capability in providers:
                    first = providers[capability]
                    raise PluginError(f"Duplicate capability {capability!r}: {first.name} and {plugin.name}")
                providers[capability] = plugin

        for plugin in pending:
            missing = set(plugin.requires) - providers.keys()
            if missing:
                raise PluginError(f"Missing capabilities for plugin {plugin.name}: {', '.join(sorted(missing))}")

        ordered: List[PluginEntry] = []
        available = set()
        while pending:
            ready = [plugin for plugin in pending if available.issuperset(plugin.requires)]
            if not ready:
                blocked = ', '.join(plugin.name for plugin in pending)
                raise PluginError(f"Cyclic capability dependencies block plugins: {blocked}")
            for plugin in ready:
                available.update(plugin.provides)
                pending.remove(plugin)
            ordered.extend(ready)

        self.plugins = tuple(ordered)
        self._providers = providers

    def provider(self, capability: str) -> PluginEntry:
        try:
            return self._providers[capability]
        except KeyError as exc:
            raise PluginError(f"No plugin provider for capability {capability}") from exc
