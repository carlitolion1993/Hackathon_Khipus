"""Prueba sin conexión: simula a Claude con un cliente falso.
Ejecutar:  python tests/test_mock.py
"""
import sys
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent import process_message, results_to_dataframe, dataframe_to_excel_bytes, DEFAULT_PROFILE


def tu(id_, name, **inp):
    return NS(type="tool_use", id=id_, name=name, input=inp)


class FakeClient:
    """Respuesta 1: llamada inválida (cantidad 0) + clasificación.
    Respuesta 2: corrige el pedido, marca faltantes y redacta la respuesta.
    Respuesta 3: texto final."""
    def __init__(self):
        self.calls = 0
        self.messages = self

    def create(self, **kw):
        self.calls += 1
        if self.calls == 1:
            return NS(stop_reason="tool_use", content=[
                tu("a", "classify_message", category="pedido", urgency="alta", reason="Pedido para mañana"),
                tu("b", "save_order", items=[{"product": "Salteña", "quantity": 0}]),
            ])
        if self.calls == 2:
            return NS(stop_reason="tool_use", content=[
                tu("c", "save_order", customer="Juan", items=[{"product": "Salteña", "quantity": 100, "unit": "unidad"}],
                   delivery_date="viernes"),
                tu("d", "flag_missing_info", missing=["dirección de entrega"]),
                tu("e", "draft_reply", reply="Hola, ¿a qué dirección entregamos?"),
            ])
        return NS(stop_reason="end_turn", content=[NS(type="text", text="Listo")])


r = process_message(FakeClient(), "hola quiero 100 salteñas para el viernes", DEFAULT_PROFILE)
assert r["category"] == "pedido" and r["urgency"] == "alta", r
assert r["order"]["items"][0]["quantity"] == 100, r
assert r["missing"] == ["dirección de entrega"], r
assert r["reply"].startswith("Hola"), r
assert r["error"] is None, r

df = results_to_dataframe([r])
assert len(df) == 1 and df.iloc[0]["Estado"] == "Faltan datos"
assert len(dataframe_to_excel_bytes(df)) > 1000
print("OK: bucle del agente, validación, DataFrame y Excel funcionan")
