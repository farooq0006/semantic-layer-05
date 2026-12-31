import gradio as gr
from test_agent import run_demo
import mcp_server


def chat_respond(message: str, history: list):
    if not message or not message.strip():
        return "", history

    history = list(history or [])
    history.append({"role": "user", "content": message})

    try:
        reply = run_demo(message)
        if not reply:
            reply = "No text response was returned by the agent."
    except Exception as exc:
        reply = (
            "**Request blocked or failed safely:**\n\n"
            f"`{exc}`\n\n"
            "_No raw SQL was executed against BigQuery._"
        )

    history.append({"role": "assistant", "content": reply})
    return "", history


def use_example(text: str):
    return text


def load_metrics_markdown() -> str:
    try:
        catalog = mcp_server.list_approved_metrics()
        metrics = catalog.get("metrics", catalog) if isinstance(catalog, dict) else {}
        if isinstance(metrics, dict) and metrics:
            return "\n".join(f"- `{name}`" for name in metrics.keys())
    except Exception:
        pass
    return (
        "- `total_gross_revenue`\n"
        "- `total_gross_margin`\n"
        "- `gross_margin_pct`\n"
        "- `total_orders`\n"
        "- `return_rate_pct`"
    )


light_theme = gr.themes.Default(
    primary_hue="blue",
    secondary_hue="slate",
    neutral_hue="slate",
    font=[gr.themes.GoogleFont("Roboto"), "Arial", "sans-serif"],
)

with gr.Blocks(title="Governed Semantic Layer (semantic-layer-05)") as demo:
    gr.Markdown(
        "# Governed Semantic Layer (`semantic-layer-05`)\n"
        "Powered by **BigQuery** (`semantic_gold.mart_revenue_summary`), **Dataform**, "
        "**FastMCP** (`consumption_metrics.yaml` v2.0.0), and **Gemini 3.5 Flash-Lite**."
    )

    with gr.Row():
        # Left column: Governance Control Plane
        with gr.Column(scale=1, min_width=280):
            gr.Markdown("### Control Plane")
            gr.Markdown(
                "**Active Serving Mart**\n"
                "`semantic_gold.mart_revenue_summary`\n\n"
                "**Audit Sink**\n"
                "`semantic_gold.agent_audit_log`"
            )
            gr.Markdown("### Approved Metrics (v2.0.0)")
            gr.Markdown(load_metrics_markdown())
            gr.Markdown(
                "### Allowed Dimensions\n"
                "`category` · `brand` · `country` · `order_date`"
            )
            gr.Markdown(
                "### Demo Prompts\n"
                "Click a prompt below to load it into the chat:"
            )
            ex1 = gr.Button(
                "Revenue, margin % & return rate by category and brand",
                size="sm",
            )
            ex2 = gr.Button(
                "Compare total orders and gross margin by country",
                size="sm",
            )
            ex3 = gr.Button(
                "Guardrail test: Query unapproved metric 'discount_leakage'",
                size="sm",
            )

        # Right column: Live Chat Window
        with gr.Column(scale=3):
            chatbot = gr.Chatbot(
                label="Agent Chat (FastMCP Governed Tools Only)",
                height=520,
            )
            with gr.Row():
                msg_box = gr.Textbox(
                    placeholder="Ask a governed question about revenue, gross margin, orders, or return rates...",
                    show_label=False,
                    scale=5,
                )
                send_btn = gr.Button("Send", variant="primary", scale=1)
            clear_btn = gr.Button("Clear Chat", size="sm")

    # Wire button clicks and Enter key
    send_btn.click(chat_respond, [msg_box, chatbot], [msg_box, chatbot])
    msg_box.submit(chat_respond, [msg_box, chatbot], [msg_box, chatbot])
    clear_btn.click(lambda: ("", []), None, [msg_box, chatbot])

    ex1.click(
        lambda: "Compare gross revenue, gross margin percentage, and return rate across product categories and brands.",
        None,
        msg_box,
    )
    ex2.click(
        lambda: "Compare total orders and total gross margin by country.",
        None,
        msg_box,
    )
    ex3.click(
        lambda: "Query the metric discount_leakage grouped by warehouse_id.",
        None,
        msg_box,
    )

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=8080, theme=light_theme)
