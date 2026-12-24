# bot.py — OFO Store Bot: /zaplacone + /dodaj + /dodajlink + /usunplik + /produkty + /ping
# wymagania: discord.py==2.3.2, python-dotenv==1.0.0, aiohttp, audioop-lts

import discord
from discord.ext import commands
from discord import app_commands
import os, datetime, aiohttp, traceback
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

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
    return datetime.datetime.now(datetime.timezone.utc)

@bot.event
async def on_ready():
    print(f"[+] Bot online: {bot.user}")
    print(f"[+] BASE_DIR: {BASE_DIR}")
    try:
        synced = await tree.sync()
        print(f"[+] Synced {len(synced)} commands")
    except Exception as e:
        print(f"[-] Sync error: {e}")

# ===== /zaplacone (3 WYMAGANE POLA) =====
@tree.command(name="zaplacone", description="Wyślij plik na tym kanale")
@app_commands.describe(
    produkt="deepseek / chatgpt / ddos / ofoonline",
    kupujacy="Nick gracza kupującego (@wzmianka)",
    sprzedajacy="Nick sprzedającego (@wzmianka)"
)
async def zaplacone_cmd(
    interaction: discord.Interaction,
    produkt: str,
    kupujacy: discord.Member,
    sprzedajacy: discord.Member
):
    try:
        await interaction.response.defer(ephemeral=True)
    except Exception as e:
        print(f"[-] defer error: {e}")
        return

    try:
        key = produkt.lower().strip()
        if key not in PRODUCTS:
            await interaction.followup.send(
                f"❌ Nieznany produkt: `{produkt}`\nDostępne: {', '.join(PRODUCTS.keys())}",
                ephemeral=True
            )
            return

        p = PRODUCTS[key]
        file_path = os.path.join(BASE_DIR, p["file"])

        print(f"[+] /zaplacone: {key}, file={file_path}, exists={os.path.exists(file_path)}")

        if not os.path.exists(file_path):
            await interaction.followup.send(
                f"❌ Brak pliku `{p['file']}` na serwerze.", ephemeral=True
            )
            return

        e = discord.Embed(
            title="✅ Płatność potwierdzona!",
            description=(
                f"**Produkt:** {p['emoji']} **{p['name']}**\n\n"
                f"**Kupujący:** {kupujacy.mention}\n"
                f"**ID kupującego:** `{kupujacy.id}`\n\n"
                f"**Sprzedający:** {sprzedajacy.mention}\n"
                f"**ID sprzedającego:** `{sprzedajacy.id}`\n\n"
                f"Dziękujemy za zakup w **OFO Store**!\n"
                f"Plik do pobrania znajduje się w załączniku poniżej 👇"
            ),
            color=discord.Color.green()
        )
        e.set_thumbnail(url=kupujacy.display_avatar.url)
        e.set_footer(text="OFO // Anonymous Security Division")
        e.timestamp = now()

        await interaction.channel.send(embed=e, file=discord.File(file_path))
        await interaction.followup.send("✅ Plik wysłany.", ephemeral=True)
        print(f"[+] /zaplacone OK: {key}")

    except Exception as ex:
        print(f"[-] /zaplacone ERROR: {ex}")
        traceback.print_exc()
        try:
            await interaction.followup.send(f"❌ Błąd: `{ex}`", ephemeral=True)
        except Exception:
            pass

# ===== /dodaj (plik z załącznika na hosting) =====
@tree.command(name="dodaj", description="Dodaj plik z załącznika na hosting")
@app_commands.describe(produkt="deepseek / chatgpt / ddos / ofoonline", zalacznik="Plik do zapisania")
async def dodaj_cmd(interaction: discord.Interaction, produkt: str, zalacznik: discord.Attachment):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Tylko admin.", ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)

    key = produkt.lower().strip()
    if key not in PRODUCTS:
        await interaction.followup.send(
            f"❌ Nieznany klucz: `{produkt}`\nDostępne: {', '.join(PRODUCTS.keys())}",
            ephemeral=True
        )
        return

    p = PRODUCTS[key]
    file_path = os.path.join(BASE_DIR, p["file"])

    try:
        data = await zalacznik.read()
        with open(file_path, "wb") as f:
            f.write(data)

        size_mb = len(data) / (1024 * 1024)
        await interaction.followup.send(
            f"✅ Zapisano `{p['file']}` ({size_mb:.2f} MB) jako `{key}`.",
            ephemeral=True
        )
        print(f"[+] Uploaded {zalacznik.filename} -> {file_path} ({size_mb:.2f} MB)")

    except Exception as e:
        await interaction.followup.send(f"❌ Błąd zapisu: `{e}`", ephemeral=True)

# ===== /dodajlink (plik z linku na hosting) =====
@tree.command(name="dodajlink", description="Pobierz plik z linku i zapisz na hostingu")
@app_commands.describe(url="Link do pliku", nazwa="Klucz produktu (np. ddos)")
async def dodajlink_cmd(interaction: discord.Interaction, url: str, nazwa: str):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Tylko admin.", ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)

    key = nazwa.lower().strip()
    if key not in PRODUCTS:
        await interaction.followup.send(
            f"❌ Nieznany klucz: `{nazwa}`\nDostępne: {', '.join(PRODUCTS.keys())}",
            ephemeral=True
        )
        return

    p = PRODUCTS[key]
    file_path = os.path.join(BASE_DIR, p["file"])

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status != 200:
                    await interaction.followup.send(f"❌ HTTP {resp.status}", ephemeral=True)
                    return
                data = await resp.read()

        with open(file_path, "wb") as f:
            f.write(data)

        size_mb = len(data) / (1024 * 1024)
        await interaction.followup.send(
            f"✅ Zapisano `{p['file']}` ({size_mb:.2f} MB)", ephemeral=True
        )
        print(f"[+] Downloaded {url} -> {file_path} ({size_mb:.2f} MB)")

    except Exception as e:
        await interaction.followup.send(f"❌ Błąd: `{e}`", ephemeral=True)

# ===== /usunplik =====
@tree.command(name="usunplik", description="Usuń plik z hostingu")
@app_commands.describe(nazwa="Klucz produktu")
async def usunplik_cmd(interaction: discord.Interaction, nazwa: str):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Tylko admin.", ephemeral=True)
        return

    key = nazwa.lower().strip()
    if key not in PRODUCTS:
        await interaction.response.send_message(f"❌ Nieznany klucz: `{nazwa}`", ephemeral=True)
        return

    p = PRODUCTS[key]
    file_path = os.path.join(BASE_DIR, p["file"])
    if not os.path.exists(file_path):
        await interaction.response.send_message(f"❌ Plik `{p['file']}` nie istnieje.", ephemeral=True)
        return

    os.remove(file_path)
    await interaction.response.send_message(f"🗑️ Usunięto `{p['file']}`.", ephemeral=True)

# ===== /produkty =====
@tree.command(name="produkty", description="Lista produktów")
async def produkty_cmd(interaction: discord.Interaction):
    e = discord.Embed(title="📦 OFO Store — Produkty", color=discord.Color.green())
    for key, p in PRODUCTS.items():
        exists = os.path.exists(os.path.join(BASE_DIR, p["file"]))
        status = "✅" if exists else "❌"
        e.add_field(
            name=f"{p['emoji']} {p['name']} {status}",
            value=f"`/zaplacone {key}`",
            inline=False
        )
    e.set_footer(text="OFO // Anonymous Security Division")
    e.timestamp = now()
    await interaction.response.send_message(embed=e, ephemeral=True)

# ===== /ping =====
@tree.command(name="ping", description="Ping")
async def ping_cmd(interaction: discord.Interaction):
    await interaction.response.send_message(f"🏓 Pong! {round(bot.latency * 1000)}ms", ephemeral=True)

@tree.error
async def on_tree_error(interaction: discord.Interaction, error):
    print(f"[-] tree error: {error}")
    traceback.print_exc()
    try:
        await interaction.response.send_message(f"❌ Błąd: {error}", ephemeral=True)
    except Exception:
        pass

if __name__ == "__main__":
    if not TOKEN:
        print("[-] DISCORD_TOKEN not set")
        exit(1)
    bot.run(TOKEN)
