from pathlib import Path
root=Path(__file__).parent
html=(root/"index.template.html").read_text(encoding="utf-8")
html=html.replace("/* ENGINE_INSERT */",(root/"engine.js").read_text(encoding="utf-8"))
html=html.replace("/* LIVE_INSERT */",(root/"live.js").read_text(encoding="utf-8"))
html=html.replace("/* APP_INSERT */",(root/"app.js").read_text(encoding="utf-8"))
(root/"Atlas_Quant_Desk.html").write_text(html,encoding="utf-8")
print("Built Atlas_Quant_Desk.html")
