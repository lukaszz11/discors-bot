# bot.py — OFO Store Bot: dynamiczne produkty + /zaplacone + /dodaj + /dodajlink
# wymagania: discord.py==2.3.2, python-dotenv==1.0.0, aiohttp, audioop-lts

import discord
from discord.ext import commands
from discord import app_commands
import os, datetime, aiohttp, json, traceback, re
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PRODUCTS_FILE = os.path.join(BASE_DIR, "products.json")

DEFAULT_PRODUCTS = {
    "deepseek":   {"name": "Deepseek Prompt By OFO",  "file": "Deepseek_prompt_By_OFO.txt",  "emoji": "🧠"},
    "chatgpt":    {"name": "ChatGPT Prompt By OFO",   "file": "Chat_gpt_prompt_By_OFO.txt", "emoji": "🤖"},
    "ddos":       {"name": "ddos By OFO",             "file": "ddos By OFO.exe",            "emoji": "💥"},
    "ofoonline":  {"name": "OFO.online.jar",          "file": "OFO.online.jar",             "emoji": "🌐"},
}

def load_products():
    if os.path.exists(PRODUCTS_FILE):
        try:
            with open(PRODUCTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and data:
                return data
        except Exception:
            pass
    return dict(DEFAULT_PRODUCTS)

def save_products(products):
    with open(PRODUCTS_FILE, "w", encoding="utf-8") as f:
        json.dump(products, f, indent=2, ensure_ascii=False)

PRODUCTS = load_products()

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree

def now():
    return datetime.datetime.now(datetime.timezone.utc)

def extract_filename(url, resp, key):
    """Wyciąga nazwę pliku z URL albo z Content-Disposition. Rozszerzenie zachowane."""
    # 1. Content-Disposition
    cd = resp.headers.get("Content-Disposition", "")
    m = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)"?', cd)
    if m:
        name = m.group(1).strip()
        if "." in name:
            return name
    # 2. Ostatni segment URL
    last = url.split("/")[-1].split("?")[0]
    if last and "." in last:
        return last
    # 3. Content-Type → rozszerzenie
    ct = resp.headers.get("Content-Type", "").lower()
    ext_map = {
        "application/zip": ".zip",
        "application/x-zip-compressed": ".zip",
        "application/x-rar-compressed": ".rar",
        "application/x-msdownload": ".exe",
        "application/octet-stream": ".exe",
        "text/plain": ".txt",
        "application/java-archive": ".jar",
        "application/pdf": ".pdf",
        "application/x-executable": ".exe",
    }
    for ctype, ext in ext_map.items():
        if ctype in ct:
            return f"{key}{ext}"
    # 4. fallback — .bin
    return f"{key}.bin"

@bot.event
async def on_ready():
    print(f"[+] Bot online: {bot.user}")
    print(f"[+] BASE_DIR: {BASE_DIR}")
    print(f"[+] Products: {list(PRODUCTS.keys())}")
    try:
        synced = await tree.sync()
        print(f"[+] Synced {len(synced)} commands")
    except Exception as e:
        print(f"[-] Sync error: {e}")

# ===== /zaplacone =====
@tree.command(name="zaplacone", description="Wyślij plik na tym kanale")
@app_commands.describe(
    produkt="Klucz produktu (z /produkty)",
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

        if not os.path.exists(file_path):
            await interaction.followup.send(
                f"❌ Brak pliku `{p['file']}` na serwerze.", ephemeral=True
            )
            return

        e = discord.Embed(
            title="✅ Płatność potwierdzona!",
            description=(
                f"**Produkt:** {p.get('emoji','📦')} **{p['name']}**\n\n"
                f"**Kupujący:** {kupujacy.mention}\n\n"
                f"**Sprzedający:** {sprzedajacy.mention}\n\n"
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

# ===== /dodajprodukt — nowy produkt z linku =====
@tree.command(name="dodajprodukt", description="Dodaj nowy produkt z linku")
@app_commands.describe(
    klucz="Krótki klucz (np. enigma)",
    nazwa="Nazwa wyświetlana (np. Enigma Legit v4)",
    url="Link do pliku",
    emoji="Emoji (opcjonalnie, np. 🌍)"
)
async def dodajprodukt_cmd(
    interaction: discord.Interaction,
    klucz: str,
    nazwa: str,
    url: str,
    emoji: str = "📦"
):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Tylko admin.", ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)

    key = klucz.lower().strip()
    if key in PRODUCTS:
        await interaction.followup.send(
            f"❌ Produkt `{key}` już istnieje. Użyj `/usunprodukt {key}` żeby usunąć.",
            ephemeral=True
        )
        return

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status != 200:
                    await interaction.followup.send(f"❌ HTTP {resp.status}", ephemeral=True)
                    return
                data = await resp.read()
                filename = extract_filename(url, resp, key)

        file_path = os.path.join(BASE_DIR, filename)
        with open(file_path, "wb") as f:
            f.write(data)

        PRODUCTS[key] = {"name": nazwa, "file": filename, "emoji": emoji}
        save_products(PRODUCTS)

        size_mb = len(data) / (1024 * 1024)
        await interaction.followup.send(
            f"✅ Dodano produkt `{key}`: **{nazwa}**\n"
            f"Plik: `{filename}` ({size_mb:.2f} MB)\n"
            f"Komenda: `/zaplacone {key}`",
            ephemeral=True
        )
        print(f"[+] New product: {key} -> {filename} ({size_mb:.2f} MB)")

    except Exception as e:
        await interaction.followup.send(f"❌ Błąd: `{e}`", ephemeral=True)
        traceback.print_exc()

# ===== /dodaj — plik z załącznika =====
@tree.command(name="dodaj", description="Dodaj plik z załącznika do istniejącego produktu")
@app_commands.describe(produkt="Klucz produktu", zalacznik="Plik do zapisania")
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
    # zachowaj rozszerzenie z załącznika
    ext = os.path.splitext(zalacznik.filename)[1] or os.path.splitext(p["file"])[1]
    new_file = f"{key}{ext}"
    file_path = os.path.join(BASE_DIR, new_file)

    try:
        data = await zalacznik.read()
        with open(file_path, "wb") as f:
            f.write(data)

        # aktualizuj products.json
        PRODUCTS[key]["file"] = new_file
        save_products(PRODUCTS)

        size_mb = len(data) / (1024 * 1024)
        await interaction.followup.send(
            f"✅ Zapisano `{new_file}` ({size_mb:.2f} MB) jako `{key}`.",
            ephemeral=True
        )
        print(f"[+] Uploaded {zalacznik.filename} -> {file_path}")

    except Exception as e:
        await interaction.followup.send(f"❌ Błąd zapisu: `{e}`", ephemeral=True)

# ===== /dodajlink — podmień plik produktu z linku =====
@tree.command(name="dodajlink", description="Pobierz plik z linku i zapisz jako produkt")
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

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status != 200:
                    await interaction.followup.send(f"❌ HTTP {resp.status}", ephemeral=True)
                    return
                data = await resp.read()
                filename = extract_filename(url, resp, key)

        file_path = os.path.join(BASE_DIR, filename)
        with open(file_path, "wb") as f:
            f.write(data)

        PRODUCTS[key]["file"] = filename
        save_products(PRODUCTS)

        size_mb = len(data) / (1024 * 1024)
        await interaction.followup.send(
            f"✅ Zapisano `{filename}` ({size_mb:.2f} MB) jako `{key}`.", ephemeral=True
        )

    except Exception as e:
        await interaction.followup.send(f"❌ Błąd: `{e}`", ephemeral=True)

# ===== /usunprodukt =====
@tree.command(name="usunprodukt", description="Usuń produkt z listy i hostingu")
@app_commands.describe(klucz="Klucz produktu")
async def usunprodukt_cmd(interaction: discord.Interaction, klucz: str):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Tylko admin.", ephemeral=True)
        return

    key = klucz.lower().strip()
    if key not in PRODUCTS:
        await interaction.response.send_message(f"❌ Nieznany klucz: `{klucz}`", ephemeral=True)
        return

    p = PRODUCTS.pop(key)
    save_products(PRODUCTS)

    file_path = os.path.join(BASE_DIR, p["file"])
    if os.path.exists(file_path):
        os.remove(file_path)

    await interaction.response.send_message(
        f"🗑️ Usunięto produkt `{key}` ({p['name']}).", ephemeral=True
    )

# ===== /produkty =====
@tree.command(name="produkty", description="Lista produktów")
async def produkty_cmd(interaction: discord.Interaction):
    e = discord.Embed(title="📦 OFO Store — Produkty", color=discord.Color.green())
    if not PRODUCTS:
        e.description = "*Brak produktów.*"
    else:
        for key, p in PRODUCTS.items():
            exists = os.path.exists(os.path.join(BASE_DIR, p["file"]))
            status = "✅" if exists else "❌"
            e.add_field(
                name=f"{p.get('emoji','📦')} {p['name']} {status}",
                value=f"Klucz: `{key}` • Plik: `{p['file']}` • `/zaplacone {key}`",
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
