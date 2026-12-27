"""How the chat screen looks. No agent logic here: you can ignore this file while learning the agent."""

from shop_assistant.shop.catalog import PRICES, STOCK

# Fonts: Bricolage Grotesque for headings, Figtree for text.
HEAD = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800'
    '&family=Figtree:wght@400;500;700&display=swap" rel="stylesheet">'
)


# ⑲ The shop sign and the shelf of price tags
def header():
    """Why: shoppers see what is on sale before they ask. It reads catalog.py,
    so the tags can never disagree with what the tools answer.
    """
    tags = ""
    for n, (item, price) in enumerate(PRICES.items()):
        count = STOCK[item]
        status = "sold out" if count == 0 else f"{count} left"
        tags += (f'<li class="tag{" out" if count == 0 else ""}" style="--i:{n}">'
                 f'<span class="name">{item.title()}</span><b>₹{price:,}</b><small>{status}</small></li>')
    return ('<div class="awning"></div><div class="sign"><h1>Smart Shop <em>Assistant</em></h1>'
            '<p>Ask about a price, the stock, or what fits your budget.</p></div>'
            f'<ul class="shelf">{tags}</ul>')


# ⑳ Colours, shapes and motion
CSS = """
:root, .dark {
  --ink: #0b2b2a; --ink2: #12403c; --cream: #fff5e1; --gold: #ffb627; --coral: #ff5a5f; --mint: #35d6a0;
  --body-background-fill: var(--ink); --body-text-color: var(--cream); --body-text-color-subdued: #a9cfc4;
  --background-fill-primary: var(--cream); --background-fill-secondary: var(--ink2);
  --block-background-fill: transparent; --block-border-width: 0px; --border-color-primary: #e8d8b4;
  --input-background-fill: #fff; --color-accent: var(--coral); --color-accent-soft: #ffe4c2;
  --button-primary-background-fill: var(--coral); --button-primary-background-fill-hover: #ff7a4d;
  --button-primary-text-color: #fff; --button-secondary-background-fill: #fff;
  --button-secondary-text-color: var(--ink); --font: 'Figtree', sans-serif;
}
body, gradio-app { background: radial-gradient(circle at 12% 0%, #1d5c52 0, transparent 40%),
  radial-gradient(circle at 92% 18%, #5a2a3c 0, transparent 38%), var(--ink) !important; font-family: var(--font) !important; }
.gradio-container { background: transparent !important; max-width: 860px !important; margin: 0 auto !important; }

.awning { height: 34px; border-radius: 16px 16px 0 0;
  background: repeating-linear-gradient(90deg, var(--coral) 0 44px, var(--cream) 44px 88px);
  -webkit-mask: radial-gradient(22px at 50% calc(100% - 22px), #000 98%, transparent) 0 0 / 44px 100%,
    linear-gradient(#000 0 0) top / 100% 13px no-repeat;
  mask: radial-gradient(22px at 50% calc(100% - 22px), #000 98%, transparent) 0 0 / 44px 100%,
    linear-gradient(#000 0 0) top / 100% 13px no-repeat; }
.sign { text-align: center; padding: 12px 0 4px; }
.sign h1 { font: 800 clamp(30px, 6vw, 48px)/1.05 'Bricolage Grotesque', sans-serif !important; color: var(--cream); margin: 0; letter-spacing: -.02em; }
.sign em { font-style: normal; color: var(--gold); }
.sign p { color: #a9cfc4; margin: 6px 0 0; }

.shelf { list-style: none; display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; padding: 14px 0 4px !important; margin: 0 !important; }
.tag { position: relative; background: var(--cream); color: var(--ink); border-radius: 12px; padding: 16px 8px 10px; margin: 0 !important;
  text-align: center; box-shadow: 0 6px 0 rgba(0,0,0,.28); animation: rise .5s calc(var(--i) * 90ms) both; transition: transform .2s; }
.tag:hover { transform: translateY(-5px) rotate(-2deg); }
.tag::before { content: ""; position: absolute; top: 6px; left: calc(50% - 4px); width: 8px; height: 8px; border-radius: 50%; background: var(--ink); }
.tag * { color: var(--ink) !important; display: block; }
.tag .name { font-weight: 700; }
.tag b { font: 800 21px 'Bricolage Grotesque', sans-serif; }
.tag small { margin: 4px auto 0; width: fit-content; padding: 0 9px; border-radius: 20px; background: var(--mint); font-weight: 700; }
.tag.out { background: #cbbfa8; }
.tag.out small { background: var(--coral); color: #fff !important; transform: rotate(-6deg); }
@keyframes rise { from { opacity: 0; transform: translateY(14px); } }

#shop-chat { background-color: var(--cream) !important; border: 3px solid var(--gold) !important; border-radius: 22px !important;
  box-shadow: 0 18px 40px rgba(0,0,0,.4); overflow: hidden; }
#shop-chat .wrapper { background-color: var(--cream) !important; }
#shop-chat .bubble-wrap { background-image: radial-gradient(#e2cb96 1.3px, transparent 1.3px) !important; background-size: 18px 18px !important; }
#shop-chat * { --body-text-color: var(--ink); --body-text-color-subdued: #6b6250; }
#shop-chat .placeholder *, #shop-chat .example *, #shop-chat .message-row .message * { color: var(--ink) !important; }
#shop-chat .placeholder h3 { font: 800 24px 'Bricolage Grotesque', sans-serif; text-align: center; padding: 0 16px; }
#shop-chat .user.message, #shop-chat .bot.message { font-size: 16px; line-height: 1.5; box-shadow: 0 3px 0 rgba(11,43,42,.14); animation: rise .35s both; }
#shop-chat .user.message { background: var(--gold) !important; border: 0 !important; border-radius: 20px 20px 4px 20px !important; }
#shop-chat .bot.message { background: #fff !important; border: 0 !important; border-left: 6px solid var(--mint) !important;
  border-radius: 6px 20px 20px 20px !important; }
/* Gradio nests a second .message inside each bubble: keep it invisible */
#shop-chat .message .message { background: transparent !important; border: 0 !important; box-shadow: none !important; }
#shop-chat .example { background: #fff !important; border: 2px solid var(--ink) !important; border-radius: 16px !important;
  box-shadow: 4px 4px 0 var(--coral); transition: transform .15s, box-shadow .15s; }
#shop-chat .example:hover { transform: translate(-2px, -2px); box-shadow: 7px 7px 0 var(--coral); }

#shop-input, #shop-input .form, #shop-input label, #shop-input .input-container, .form:has(#shop-input) { background: transparent !important; border: 0 !important; box-shadow: none !important; }
/* the strip Gradio paints behind the input box */
.gr-group, .styler { background: transparent !important; box-shadow: none !important; }
#shop-input textarea { background: #fff !important; color: var(--ink) !important; border-radius: 16px !important;
  border: 3px solid var(--mint) !important; font-size: 16px !important; }
#shop-input textarea:focus { border-color: var(--gold) !important; box-shadow: 0 0 0 4px rgba(255,182,39,.3) !important; }
#shop-input button { border-radius: 50% !important; }
footer { display: none !important; }
@media (max-width: 640px) { .shelf { grid-template-columns: repeat(2, 1fr); } }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
"""
