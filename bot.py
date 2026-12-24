# bot.py — OFO Store Bot: /zaplacone wysyła plik na tym kanale gdzie wpisano
# wymagania: discord.py==2.3.2, python-dotenv==1.0.0

import discord
from discord.ext import commands
from discord import app_commands
import os, datetime
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ===== PRODUKTY =====
PRODUCTS = {
    "deepseek":   {"name": "Deepseek Prompt By OFO",  "file": "Deepseek_prompt_By_OFO.txt",  "emoji": "🧠"},
    "chatgpt":    {"name": "ChatGPT Prompt By OFO",   "file": "Chat_gpt_prompt_By_OFO.txt", "emoji": "🤖"},
    "ddos":       {"name": "ddos By OFO",             "file": "ddos By OFO.exe",            "emoji": "💥"},
    "ofoonline":  {"name": "OFO.online.jar",          "file": "OFO.online.jar",             "emoji": "🌐"},
}

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree

def now():
    return datetime.datetime.utcnow()

@bot.event
async def on_ready():
    print(f"[+] Bot online: {bot.user}")
    print(f"[+] BASE_DIR: {BASE_DIR}")
    print(f"[+] Files in BASE_DIR: {os.listdir(BASE_DIR)}")
    try:
        synced = await tree.sync()
        print(f"[+] Synced {len(synced)} commands")
    except Exception as e:
        print(f"[-] Sync error: {e}")

@tree.command(name="zaplacone", description="Wyślij plik na tym kanale")
@app_commands.describe(produkt="deepseek / chatgpt / ddos / ofoonline")
async def zaplacone_cmd(interaction: discord.Interaction, produkt: str):
    key = produkt.lower()
    if key not in PRODUCTS:
        await interaction.response.send_message(
            f"❌ Nieznany produkt: `{produkt}`\nDostępne: {', '.join(PRODUCTS.keys())}",
            ephemeral=True
        )
        return

    p = PRODUCTS[key]
    file_path = os.path.join(BASE_DIR, p["file"])

    if not os.path.exists(file_path):
        await interaction.response.send_message(
            f"❌ Brak pliku `{p['file']}` w folderze bota.\n"
            f"Szukam w: `{BASE_DIR}`\n"
            f"Dostępne pliki: `{', '.join(os.listdir(BASE_DIR))}`",
            ephemeral=True
        )
        return

    buyer = interaction.user

    e = discord.Embed(
        title="✅ Płatność potwierdzona!",
        description=(
            f"**Produkt:** {p['emoji']} **{p['name']}**\n"
            f"**Kupujący:** {buyer.mention}\n"
            f"**ID kupującego:** `{buyer.id}`\n\n"
            f"Dziękujemy za zakup w **OFO Store**!\n"
            f"Plik do pobrania znajduje się w załączniku poniżej 👇"
        ),
        color=discord.Color.green()
    )
    e.set_thumbnail(url=buyer.display_avatar.url)
    e.set_footer(text=f"OFO // Anonymous Security Division • ID: {buyer.id}")
    e.timestamp = now()

    await interaction.channel.send(embed=e, file=discord.File(file_path))
    await interaction.response.send_message("✅ Plik wysłany.", ephemeral=True)

@tree.command(name="produkty", description="Lista produktów")
async def produkty_cmd(interaction: discord.Interaction):
    e = discord.Embed(title="📦 OFO Store — Produkty", color=discord.Color.green())
    for key, p in PRODUCTS.items():
        e.add_field(
            name=f"{p['emoji']} {p['name']}",
            value=f"`/zaplacone {key}`",
            inline=False
        )
    e.set_footer(text="OFO // Anonymous Security Division")
    e.timestamp = now()
    await interaction.response.send_message(embed=e, ephemeral=True)

@tree.command(name="ping", description="Ping")
async def ping_cmd(interaction: discord.Interaction):
    await interaction.response.send_message(f"🏓 Pong! {round(bot.latency * 1000)}ms", ephemeral=True)

@tree.error
async def on_tree_error(interaction: discord.Interaction, error):
    try:
        await interaction.response.send_message(f"❌ Błąd: {error}", ephemeral=True)
    except Exception:
        pass

if __name__ == "__main__":
    if not TOKEN:
        print("[-] DISCORD_TOKEN not set — sprawdź plik .env")
        exit(1)
    bot.run(TOKEN)