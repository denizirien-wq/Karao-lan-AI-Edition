from __future__ import annotations
from dataclasses import dataclass
from typing import Callable
from karaoglan.brain.base import ToolSpec, ToolCall

@dataclass
class ToolResult:
    ok: bool
    text: str

@dataclass
class _Meta:
    name: str
    description: str
    params: dict
    needs_confirm: bool

def tool(name: str, description: str, params: dict, needs_confirm: bool = False):
    def deco(fn):
        fn.tool_meta = _Meta(name, description, params, needs_confirm)
        return fn
    return deco

_TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool}

def _validate(params: dict, args: dict) -> str | None:
    props = params.get("properties", {})
    if not isinstance(args, dict):
        return "argümanlar sözlük olmalı"
    for k in args:
        if k not in props:
            return f"bilinmeyen argüman: {k}"
    for k in params.get("required", []):
        if k not in args:
            return f"eksik argüman: {k}"
    for k, v in args.items():
        t = _TYPES.get(props[k].get("type"))
        if t and (not isinstance(v, t) or (props[k].get("type") in ("integer", "number") and isinstance(v, bool))):
            return f"argüman türü yanlış: {k}"
    return None

class ToolRegistry:
    def __init__(self, *funcs: Callable):
        self._tools: dict[str, Callable] = {}
        for f in funcs:
            self.add(f)
    def add(self, fn: Callable) -> None:
        self._tools[fn.tool_meta.name] = fn
    def specs(self) -> list[ToolSpec]:
        return [ToolSpec(f.tool_meta.name, f.tool_meta.description, f.tool_meta.params) for f in self._tools.values()]
    def run(self, call: ToolCall, confirm: Callable[[str], bool]) -> ToolResult:
        fn = self._tools.get(call.name)
        if fn is None:
            return ToolResult(False, f"'{call.name}' adında bir araç yok.")
        meta = fn.tool_meta
        err = _validate(meta.params, call.args)
        if err:
            return ToolResult(False, f"Geçersiz argüman ({err}).")
        if meta.needs_confirm and not confirm(f"'{meta.name}' çalıştırılsın mı? {call.args or ''}".strip()):
            return ToolResult(False, "Kullanıcı onaylamadı, işlem yapılmadı.")
        try:
            res = fn(**call.args)
        except Exception as e:  # araç hatası asistanı çökertmesin
            return ToolResult(False, f"Araç hatası: {e}")
        return res if isinstance(res, ToolResult) else ToolResult(True, str(res))
