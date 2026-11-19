"""Work 内部扩展点，按底座注册顺序分发回调。"""
from copy import deepcopy
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass(frozen=True)
class WorkContribution:
    name: str
    suggest_checkpoint: Optional[Callable] = None
    validate_close: Optional[Callable] = None
    observe_committed: Optional[Callable] = None
    context: Optional[Callable] = None
    annotate_checkpoint: Optional[Callable] = None


class WorkExtensions:
    def __init__(self, contributions=()):
        self.contributions = tuple(contributions)
        names = [item.name for item in self.contributions]
        if any(not isinstance(name, str) or not name.strip() for name in names) or len(names) != len(set(names)):
            raise ValueError('Work contribution names must be non-empty and unique')
        for item in self.contributions:
            for method in ('suggest_checkpoint', 'validate_close', 'observe_committed', 'context', 'annotate_checkpoint'):
                value = getattr(item, method)
                if value is not None and not callable(value):
                    raise ValueError(f'{item.name}: {method} must be callable')

    def _checkpoint_notes(self, method, label, work, payload):
        result = []
        for item in self.contributions:
            callback = getattr(item, method)
            if callback is not None:
                try:
                    notes = callback(deepcopy(work), deepcopy(payload))
                except Exception as exc:
                    raise ValueError(f'{item.name}: {label} failed: {exc}') from exc
                if not isinstance(notes, list) or any(not isinstance(text, str) or not text.strip() for text in notes):
                    raise ValueError(f'{item.name}: {label} must be a list of non-empty strings')
                result.extend({'source': item.name, 'text': text} for text in notes)
        return result

    def suggestions(self, work, payload):
        return self._checkpoint_notes('suggest_checkpoint', 'suggestions', work, payload)

    def annotations(self, work, payload):
        return self._checkpoint_notes('annotate_checkpoint', 'annotations', work, payload)

    def close(self, work, event):
        for item in self.contributions:
            if item.validate_close is not None:
                item.validate_close(deepcopy(work), event.model_copy(deep=True))

    def observe(self, event):
        failures = []
        for item in self.contributions:
            if item.observe_committed is not None:
                try:
                    item.observe_committed(event.model_copy(deep=True))
                except Exception as exc:
                    failures.append({'source': item.name, 'event_id': str(event.event_id), 'error': str(exc)})
        return failures

    def context(self, result):
        additions = {}
        for item in self.contributions:
            if item.context is not None:
                value = item.context(deepcopy(result))
                if not isinstance(value, dict):
                    raise ValueError(f'{item.name}: context must be a mapping')
                additions[item.name] = value
        return dict(result, plugin_context=additions) if additions else result
