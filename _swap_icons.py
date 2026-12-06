from pathlib import Path

ICON = '<svg class="icon" aria-hidden="true"><use href="#i-{name}"></use></svg>'
pairs = [
    ("🏛", "building"), ("🔍", "search"), ("📅", "calendar"), ("❤", "heart"), ("🤍", "heart"),
    ("💼", "briefcase"), ("🏢", "building"), ("🛡", "shield"), ("🌙", "moon"), ("☀", "sun"),
    ("🛒", "cart"), ("👤", "user"), ("⚖", "scale"), ("📍", "pin"), ("👥", "users"),
    ("⭐", "star"), ("★", "star"), ("💡", "bulb"), ("🌳", "leaf"), ("✨", "spark"),
    ("⚙", "settings"), ("🎯", "target"), ("📊", "chart"), ("💬", "chat"), ("📋", "clipboard"),
    ("📦", "box"), ("🔒", "lock"), ("✓", "check"), ("✔", "check"), ("✕", "x"), ("❌", "x"),
    ("✗", "x"), ("⚠", "alert"), ("💎", "gem"), ("👑", "award"), ("🎉", "spark"),
    ("🌸", "flower"), ("⚡", "zap"), ("📸", "camera"), ("🪑", "layout"), ("📜", "file"),
    ("🍽", "utensils"), ("🎵", "music"), ("💳", "card"), ("📱", "phone"), ("🏦", "bank"),
    ("🧾", "receipt"), ("✏", "edit"), ("👁", "eye"), ("💰", "rupee"), ("🖨", "print"),
]
root = Path("templates")
for path in root.rglob("*.html"):
    if path.name == "icon_sprite.html":
        continue
    text = path.read_text(encoding="utf-8")
    original = text
    text = text.replace("\ufe0f", "").replace("\u200d", "")
    for emoji, name in pairs:
        text = text.replace(emoji, ICON.format(name=name))
    text = text.replace("rgba(108,63,207", "rgba(15,118,110")
    text = text.replace("#4C2FA0", "#115E59").replace("#2D1B69", "#042F2E")
    text = text.replace("#7C3AED", "#0F766E").replace("#8B5CF6", "#14B8A6")
    text = text.replace("#6C3FCF", "#0F766E")
    if text != original:
        path.write_text(text, encoding="utf-8")
        print("updated", path)
