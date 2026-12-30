import gradio as gr
from test_agent import run_demo

demo = gr.Interface(
    fn=run_demo,
    inputs=gr.Textbox(
        label="Ask a governed analytics question",
        placeholder="e.g., Compare net revenue and profit margin across product categories and brands.",
    ),
    outputs=gr.Markdown(label="Agent Response (via Semantic Layer)"),
    title="5-Layer Semantic Layer Demo",
    description="Powered by BigQuery (`v_sales_enriched`), FastMCP (`consumption_metrics.yaml`), and Gemini 3.5 Flash-Lite.",
    examples=[
        "Compare net revenue and profit margin across product categories and brands.",
        "What is the average fulfillment time by product category?",
        "Why are Cancelled and Returned orders excluded from net revenue?",
    ],
    theme=gr.themes.Soft(),
)

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=8080)
