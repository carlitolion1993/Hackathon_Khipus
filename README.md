# 🧶 PymeFlow

Agente de IA que convierte mensajes desordenados de clientes (WhatsApp / correo) en **pedidos organizados** y **respuestas listas para enviar**, pensado para pequeños negocios de Bolivia y Latinoamérica.

> Proyecto para el Khipus.ai Hackathon · Tema: Productividad y Automatización Empresarial

## ¿Qué hace?

1. Recibes varios mensajes de clientes (pegados en la app, separados por `---`).
2. El agente clasifica cada uno: **pedido, cotización, reclamo o consulta**, y le asigna urgencia.
3. Extrae los datos del pedido (cliente, productos, cantidades, fecha y dirección de entrega).
4. Detecta **qué datos faltan** y redacta una respuesta en español pidiendo solo eso.
5. Genera un **resumen del día** y una **planilla de Excel** con los pedidos.
6. Una persona revisa, edita y aprueba cada respuesta (*human-in-the-loop*).

## Arquitectura

```
Mensaje ──► Agente Claude (tool use) ──┬─► classify_message
                                       ├─► save_order        ──► Excel (pandas)
                                       ├─► flag_missing_info
                                       └─► draft_reply
Todo lo que devuelve el modelo se valida con pydantic antes de guardarse.
```

- `agent.py`: herramientas, validación, bucle del agente, resumen y exportación a Excel.
- `app.py`: interfaz web en Streamlit.
- `sample_messages.txt`: mensajes de ejemplo para la demo.
- `tests/test_mock.py`: prueba sin conexión con un cliente simulado.

## Instalación y uso

```bash
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # y pega tu ANTHROPIC_API_KEY
streamlit run app.py
```

Abre el navegador, pulsa **Cargar ejemplos** y luego **Procesar**.
También puedes editar el **perfil del negocio** en la barra lateral para adaptarlo a tu empresa.

## Ética y uso responsable

- Ninguna respuesta se envía sin aprobación humana.
- El agente solo usa precios y políticas del perfil; no inventa datos.
- Los datos de clientes no se almacenan más allá de la sesión (solo el Excel local que tú descargas o `output/pedidos.xlsx`).
- No subas datos sensibles que no necesites para el pedido.

## Tecnologías

Claude (Anthropic API, `claude-sonnet-5-5`) · Python · Streamlit · pandas · openpyxl · pydantic · python-dotenv
